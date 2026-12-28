"""Window-lifetime audio controller. Never block the display on the player."""
import asyncio
import json
import logging
from pathlib import Path
import socket
import subprocess
import sys

from soundscape import Conductor

LOG=logging.getLogger('bay-weather')
PLAYER=Path(__file__).with_name('sound_player.py')


async def _reap(proc):
    # Allow the final 20 ms release ramp and queued audio to finish. Even a
    # blocked audio server must not keep an old worker alive indefinitely.
    for _ in range(14):
        if proc.poll() is not None:
            return
        await asyncio.sleep(.02)
    proc.kill()
    await asyncio.to_thread(proc.wait)


class Output:
    def __init__(self):
        self.sync=Conductor()
        self.process=self.sock=None
        self.retry=0.
        self.silent_since=None
        self.reaping=set()

    def submit(self,seq,cue):
        self.sync.submit(seq,cue)

    def dropped(self,seq):
        self.sync.dropped(seq)

    def stop(self,*,idle=False):
        if self.sock:
            self.sock.close()
            self.sock=None
        if self.process:
            task=asyncio.create_task(_reap(self.process))
            self.reaping.add(task)
            task.add_done_callback(self.reaping.discard)
            self.process=None
        if not idle and (self.sync.pending or self.sync.previous):
            self.sync=Conductor()

    async def close(self):
        self.stop()
        if self.reaping:
            await asyncio.gather(*self.reaping,return_exceptions=True)

    def presented(self,seq,now,options,low):
        packet=self.sync.presented(seq,now,options,low)
        if not packet or now<self.retry:
            return
        if not any(packet[k] for k in ('wind','rain','snow','runoff','levels','calls','storm','events')):
            if not self.sock:
                return
            if self.silent_since is None:
                self.silent_since=now
            elif now-self.silent_since>1.8:
                # Keep the recovery clock across genuinely silent intervals.
                self.stop(idle=True)
                return
        else:
            self.silent_since=None
        try:
            if self.process and self.process.poll() is not None:
                failed=self.process.returncode!=0
                self.stop()
                if failed:
                    raise OSError('player exited')
            if not self.sock:
                self.sock,child=socket.socketpair(socket.AF_UNIX,socket.SOCK_SEQPACKET)
                with child:
                    self.sock.setblocking(False)
                    self.sock.setsockopt(socket.SOL_SOCKET,socket.SO_SNDBUF,8192)
                    self.process=subprocess.Popen([sys.executable,'-B',str(PLAYER)],stdin=child,
                                                  stdout=subprocess.DEVNULL,close_fds=True)
            self.sock.send(json.dumps(packet,separators=(',',':')).encode())
        except BlockingIOError:
            # A wedged backend must neither stall rendering nor replay old hits.
            self.stop()
            self.retry=now+2
        except OSError as exc:
            LOG.warning('Wallpaper audio unavailable; retry in 30 s: %s',exc)
            self.stop()
            self.retry=now+30
