"""Background text-to-speech queue."""

from __future__ import annotations

import queue
import threading

import pyttsx3


class SpeechQueue:
    """Keep speech synthesis off the pygame event loop."""

    def __init__(self) -> None:
        self.messages: queue.Queue[str | None] = queue.Queue()
        self.error: str | None = None
        self._state_lock = threading.Lock()
        self._speaking = threading.Event()
        self.thread = threading.Thread(target=self._run, daemon=True)
        self.thread.start()

    @property
    def is_busy(self) -> bool:
        return self._speaking.is_set()

    def say(self, text: str) -> None:
        with self._state_lock:
            while True:
                try:
                    self.messages.get_nowait()
                except queue.Empty:
                    break
            self._speaking.set()
            self.messages.put(text)

    def close(self) -> None:
        self.messages.put(None)

    def _run(self) -> None:
        try:
            engine = pyttsx3.init()
        except Exception as error:
            self.error = f"Text-to-speech unavailable: {error}"
            self._speaking.clear()
            return

        while True:
            message = self.messages.get()
            if message is None:
                engine.stop()
                self._speaking.clear()
                return
            try:
                engine.say(message)
                engine.runAndWait()
            except Exception as error:
                self.error = f"Text-to-speech failed: {error}"
            finally:
                with self._state_lock:
                    if self.messages.empty():
                        self._speaking.clear()
