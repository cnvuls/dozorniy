import asyncio
import time
import uuid

from core.events import ConnectedEvent, DisconnectedEvent, EventBus
from core.registry import FeatureRegistry
from core.responses.base import ResponseHandler
from features.screen.logic import SessionInactiveError, capture_screen, to_base64
from features.screen.request import ScreenRequest
from features.screen.response import FrameTimeOption, ScreenResponse


@FeatureRegistry.register(command_key="screen_rate", response_model=ScreenResponse)
class ScreenMonitor(ResponseHandler):
    def __init__(self, bus: EventBus):
        self.bus = bus
        self.interval: FrameTimeOption = FrameTimeOption.SLOW
        self._task = None
        self._interrupt_event = asyncio.Event()

        self.bus.subscribe(ConnectedEvent, self.start)
        self.bus.subscribe(DisconnectedEvent, self.stop)
        self.full = False

    async def handle(self, command: ScreenResponse):
        self.interval = command.frame_time
        self.full = command.window_fullscreen
        self._interrupt_event.set()

    async def start(self, event=None):
        if self._task is None or self._task.done():
            self._task = asyncio.create_task(self._loop())

    async def stop(self, event=None):
        if self._task and not self._task.done():
            self._task.cancel()
            self._task = None

    def capture_target(self, target) -> tuple[str, float, float]:
        framestart = time.perf_counter()
        raw_frame = capture_screen(target_size=target)
        frameend = time.perf_counter()

        base1 = time.perf_counter()
        b64 = to_base64(raw_frame)
        base2 = time.perf_counter()

        return (b64, (frameend - framestart) * 1000, (base2 - base1) * 1000)

    async def _loop(self):
        try:
            window_start = time.perf_counter()
            frames = capture = decode = kb = 0

            while True:
                self._interrupt_event.clear()
                try:
                    if self.full:
                        current_target = None
                    else:
                        current_target = (180, 60)
                    b64_string, frame_ms, base_ms = await asyncio.to_thread(
                        self.capture_target, current_target
                    )

                    req = ScreenRequest(
                        type="screen_frame",
                        img_base64=b64_string,
                        event_id=uuid.uuid4(),
                    )
                    await self.bus.publish(req)
                    frames += 1
                    kb += len(b64_string) / 1024
                    capture += frame_ms
                    decode += base_ms
                    elapsed = time.perf_counter() - window_start
                    if elapsed >= 2.0:
                        print(
                            f"mode: {'FULL' if not current_target else 'MIN'}; capture: {capture / frames}; decode: {decode / frames}; fps:{frames / elapsed}; kb {kb / frames}"
                        )
                        capture = kb = decode = frames = 0
                        window_start = time.perf_counter()
                except SessionInactiveError:
                    await asyncio.sleep(1.5)
                    continue
                except Exception as e:
                    print(f"Error: {e}")
                    await asyncio.sleep(1)
                    continue
                try:
                    await asyncio.wait_for(
                        self._interrupt_event.wait(), timeout=self.interval.value
                    )

                except asyncio.TimeoutError:
                    pass
        except asyncio.CancelledError:
            pass
