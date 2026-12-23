"""Debug kit for Scandal: control the project's own muted PCSX2 through its debug server.

  emu.py start [--iso X] [--state FILE] [--speed N]     emu.py stop | status | reset
  emu.py press circle | shot NAME | adv FRAMES | save NAME | load NAME
  emu.py run "adv 300; press circle; shot a; ..."       several steps in one go
"""
import argparse, configparser, json, os, shutil, socket, subprocess, sys, time
from pathlib import Path
ROOT = Path(__file__).resolve().parents[2]
EMU = ROOT / os.environ.get('SCANDAL_EMU', 'work/emulator/pcsx2'); EXE = EMU / 'pcsx2-qt.exe'
STATES = ROOT / 'work/emulator/states'; SHOTS = ROOT / 'work/ui/shots'
PORT = int(os.environ.get('SCANDAL_DEBUG_PORT', '21541')); PINE = os.environ.get('SCANDAL_PINE_PORT', '28141')
ORIG = ROOT / 'work/source/iso_src/Scandal (Japan).iso'

class Dbg:
    def __init__(self, timeout=60):
        self.s = socket.create_connection(('127.0.0.1', PORT), timeout); self.f = self.s.makefile('rb')
    def call(self, cmd, **p):
        self.s.sendall((json.dumps(dict(cmd=cmd, cpu='ee', **p)) + '\n').encode())
        r = json.loads(self.f.readline())
        if not r.get('ok'): raise RuntimeError(f'{cmd}: {r}')
        return r
    def read(self, a, n):
        return b''.join(bytes.fromhex(self.call('read_memory', address=a + i, length=min(65536, n - i))['hex']) for i in range(0, n, 65536))
    def write(self, a, b):
        for i in range(0, len(b), 4096): self.call('write_memory', address=a + i, data=b[i:i + 4096].hex())
    def u32(self, a): return int.from_bytes(self.read(a, 4), 'little')
    def w32(self, a, v): self.write(a, (v & 0xffffffff).to_bytes(4, 'little'))
    def regs(self):
        return {r['name']: int(r['value'], 16) & 0xffffffff for r in self.call('read_registers', category=0)['data']['GPR']['regs']}
    def setreg(self, index, v): self.call('write_register', category=0, index=index, value=hex(v))
    def adv(self, n):
        while n > 0: k = min(n, 600); self.call('frame_advance', frames=k); n -= k
    def press(self, b, hold=4, rel=6):
        self.call('controller', buttons=b)
        try: self.adv(hold)
        finally: self.call('controller', buttons='')
        self.adv(rel)
    def shot(self, name):
        SHOTS.mkdir(parents=True, exist_ok=True); p = SHOTS / f'{name}.png'
        if p.exists() and not name.startswith('t'): p = SHOTS / f'{name}_{int(time.time())}.png'
        shutil.copy2(self.call('screenshot')['path'], p); return p
    def paused(self): return self.call('status')['data']['paused']
    def wait_break(self, sec=10):
        t = time.monotonic() + sec
        while time.monotonic() < t:
            if self.paused(): return True
            time.sleep(.03)
        return False
    def reset(self): self.call('controller', buttons=''); self.call('clear_breakpoints'); self.call('emulation', action='resume')

def pine(op, slot):
    """PINE IPC: 9 = save state slot, 10 = load state slot"""
    with socket.create_connection(('127.0.0.1', int(PINE)), 10) as c:
        c.sendall((6).to_bytes(4, 'little') + bytes([op, slot])); return c.recv(16)
def state_file(slot):
    """The emulator names states after the running executable's checksum (XOR of its words), so every build has its own."""
    sys.path.insert(0, str(ROOT / 'tools'))
    from isofs import Iso
    import array
    e = Iso(str(EMU / 'game.iso')).read('SCPS_150.01'); x = 0
    for w in array.array('I', e[:len(e) & ~3]): x ^= w
    return EMU / 'sstates' / f'SCPS-15001 ({x:08X}).{slot:02d}.p2s'
def save_state(d, name, slot=9):
    old = {f: f.stat().st_mtime_ns for f in (EMU / 'sstates').glob('*.p2s')}
    pine(9, slot); d.adv(2)
    for _ in range(100):
        new = [f for f in (EMU / 'sstates').glob('*.p2s') if f.name.endswith(f'.{slot:02d}.p2s') and old.get(f) != f.stat().st_mtime_ns]
        if new:
            time.sleep(.5); STATES.mkdir(exist_ok=True); shutil.copy2(new[0], STATES / f'{name}.p2s'); return new[0].name
        time.sleep(.1)
    raise RuntimeError('state was not written')
def load_state(d, name, slot=9):
    f = state_file(slot); shutil.copy2(STATES / f'{name}.p2s', f); pine(10, slot); d.adv(3); return name

def pids():
    q = "Get-CimInstance Win32_Process -Filter \"Name='pcsx2-qt.exe'\" | Select-Object ProcessId,ExecutablePath | ConvertTo-Json -Compress"
    o = subprocess.run(['powershell', '-NoProfile', '-Command', q], capture_output=True, text=True).stdout.strip()
    r = json.loads(o) if o else []; r = [r] if isinstance(r, dict) else r
    return [x['ProcessId'] for x in r if x.get('ExecutablePath') and Path(x['ExecutablePath']).resolve() == EXE.resolve()]
def configure(speed):
    p = EMU / 'inis/PCSX2.ini'; c = configparser.ConfigParser(interpolation=None); c.optionxform = str; c.read(p, encoding='utf-8')
    for sec, kv in {
        'MemoryCards': dict(Slot1_Enable='true', Slot1_Filename='Mcd001.ps2', Slot2_Enable='false'),
        'UI': dict(SettingsVersion='1', SetupWizardIncomplete='false', ConfirmShutdown='false', PauseOnFocusLoss='false'),
        'AutoUpdater': dict(CheckAtStartup='false'),
        'Folders': dict(Bios='bios', Snapshots='snaps', Savestates='sstates', MemoryCards='memcards', Logs='logs'),
        'EmuCore': dict(EnablePINE='true', PINESlot=PINE, EnableDebugServer='true', DebugServerPort=str(PORT), EnableCheats='false'),
        'SPU2/Output': dict(OutputVolume='0', FastForwardVolume='0', OutputMuted='true', StandardVolume='0'),
        'EmuCore/GS': dict(Renderer='-1', upscale_multiplier='1'), 'Framerate': dict(NominalScalar=str(speed))}.items():
        if not c.has_section(sec): c.add_section(sec)
        for k, v in kv.items(): c.set(sec, k, v)
    with open(p, 'w', encoding='utf-8') as f: c.write(f)
def start(iso, state=None, speed=1.0):
    if pids(): raise SystemExit('already running')
    configure(speed); img = EMU / 'game.iso'
    if img.exists():
        assert img.stat().st_nlink > 1, 'game.iso is not a hard link; refusing to delete it'
        img.unlink()
    img.hardlink_to(Path(iso).resolve())
    si = subprocess.STARTUPINFO(); si.dwFlags |= subprocess.STARTF_USESHOWWINDOW; si.wShowWindow = 0
    boot = ['-statefile', str(Path(state).resolve())] if state else ['-fastboot']
    subprocess.Popen([str(EXE), '-portable', '-batch', '-nofullscreen', *boot, '--', 'game.iso'], cwd=str(EMU), startupinfo=si,
                     stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, stdin=subprocess.DEVNULL)
    for _ in range(100):
        try: Dbg(5).call('status'); return
        except Exception: time.sleep(.2)
    raise SystemExit('debug server did not come up')
def stop():
    for p in pids(): subprocess.run(['taskkill', '/PID', str(p), '/F'], capture_output=True)
    for _ in range(50):
        if not pids(): return
        time.sleep(.2)
def step(d, s):
    c, *a = s.split();
    if c == 'adv': d.adv(int(a[0]))
    elif c == 'press': d.press(a[0], *map(int, a[1:]))
    elif c == 'shot': print(d.shot(a[0]))
    elif c == 'save': print(save_state(d, a[0]))
    elif c == 'load': print(load_state(d, a[0]))
    elif c == 'poke': d.w32(int(a[0], 16), int(a[1], 0))
    elif c == 'reset': d.reset()
    elif c == 'peek': print(d.read(int(a[0], 16), int(a[1], 0)).hex(' ', 4))
    else: raise SystemExit('unknown step ' + s)
if __name__ == '__main__':
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('cmd'); ap.add_argument('args', nargs='*'); ap.add_argument('--iso', default=str(ORIG))
    ap.add_argument('--state'); ap.add_argument('--speed', type=float, default=1.0); a = ap.parse_args()
    if a.cmd == 'start': start(a.iso, a.state, a.speed)
    elif a.cmd == 'stop': stop()
    elif a.cmd == 'status': print(pids(), Dbg().call('status') if pids() else '')
    else:
        d = Dbg()
        for s in ([' '.join([a.cmd] + a.args)] if a.cmd != 'run' else a.args[0].split(';')):
            if s.strip(): step(d, s.strip())
