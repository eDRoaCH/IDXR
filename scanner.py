from pathlib import Path
import uuid
from file import File
from db import Db
import time

#TODO: should assume first scan unless first scan is specifically passed

class Scanner:

    def __init__(self, path, first_scan=False):
        if path.is_dir():
            self.path = path
        else:
            raise NotADirectoryError(f'Directory required. Got: {path}')

        self.first_scan = first_scan
        self.uuid_file = self.path / 'uuid.idxr'
        self.db = Db()
        self.scan_time = int(time.time())
        if not self.uuid_file.exists():
            if first_scan:
                self.create_uuid()
                self.db.add_scan(self.id, self.path)
            else:
                raise FileNotFoundError(f"uuid.idxr Not found in path {path}")
        self.id = uuid.UUID(self.uuid_file.read_text(encoding="utf-8").strip())



    def __repr__(self):
        result = f'SCANNER - path: {self.path}, id: {self.id}, scan_time: {self.scan_time}, first_scan: {self.first_scan}, uuid: {self.id}\n'
        return result

    def create_uuid(self):
            self.id = uuid.uuid4()
            self.uuid_file.write_text(str(self.id), encoding="utf-8")
            self.first_scan = True

    def scan(self, path=None, root=None):
        is_top_level = path is None
        if path is None:
            path = self.path
        if root is None:
            root = self.path       
        for item in path.iterdir():
            if item.name.endswith("uuid.idxr"):
                continue
            if item.is_dir():
                self.scan(item, root=self.path)
            if item.is_file():
                self.scan_file(item, root)
        if is_top_level:
            self.db.update_scan_time(self.id, self.path, self.scan_time)


    def scan_file(self, item, root):
        f = File(item, root, self.id)
        in_db = self.db.check_file(f)
        if not in_db:
            self.db.add_file(f)
        else:
            self.db.update_file(f)
