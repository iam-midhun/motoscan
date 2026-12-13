"""OBD serial worker kept off the Qt UI thread."""
from PySide6.QtCore import QObject, Signal, Slot

from motoscan.diagnostics.obd import ELM327Connection
from motoscan.diagnostics.simulator import VehicleSnapshot


class OBDWorker(QObject):
    status_changed = Signal(str, bool)
    snapshot_ready = Signal(object)
    read_finished = Signal()
    stopped = Signal()

    def __init__(self):
        super().__init__()
        self.connection: ELM327Connection | None = None
        self.stopping = False

    @Slot(str)
    def connect_port(self, port: str):
        self._close_connection()
        connection = ELM327Connection(port)
        try:
            message = connection.connect()
        except Exception as error:
            connection.close()
            self.status_changed.emit(f"Could not connect: {error}", False)
            return
        self.connection = connection
        self.status_changed.emit(message, True)
        self.read_snapshot()

    @Slot()
    def read_snapshot(self):
        if not self.connection:
            self.read_finished.emit()
            return
        try:
            snapshot: VehicleSnapshot = self.connection.read_snapshot()
            self.snapshot_ready.emit(snapshot)
        except Exception as error:
            self._close_connection()
            self.status_changed.emit(f"Adapter disconnected: {error}", False)
        finally:
            self.read_finished.emit()

    @Slot()
    def disconnect(self):
        self._close_connection()
        self.status_changed.emit("Adapter disconnected", False)

    @Slot()
    def stop(self):
        self.stopping = True
        self._close_connection()
        self.stopped.emit()

    def _close_connection(self):
        if self.connection:
            self.connection.close()
            self.connection = None
