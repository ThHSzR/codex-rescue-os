import json
from types import SimpleNamespace
from unittest import TestCase
from unittest.mock import patch
from rescue_os import recovery as r


class Recovery(TestCase):
    def test_excludes_mount_and_destination(self):
        def disk(name,mount=None):
            return dict(name=name,type="disk",size=4096,mountpoints=[mount],**{"maj:min":name})
        backup=disk("backup")
        backup["children"]=[dict(type="part",**{"maj:min":"8:1"})]
        disks=[backup,disk("live","/run/live/medium"),disk("source")]
        with patch.object(r,"DEST") as dest,patch.object(r,"inventory",return_value=disks),patch.object(r.os,"access",return_value=True):
            dest.resolve.return_value=dest
            dest.stat.return_value.st_dev=r.os.makedev(8,1)
            self.assertEqual(r.sources(),[("source","source",4096,"8:1")])

    def test_no_serial(self):
        data={"serial_number":"SECRET","smart_status":{"passed":False}}
        with patch.object(r.shutil,"which",return_value=True),patch.object(r,"inventory",return_value=[dict(type="disk",name="/dev/sdb")]),patch.object(r.subprocess,"run",return_value=SimpleNamespace(stdout=json.dumps(data),returncode=8)):
            result=r.health()
            self.assertNotIn("SECRET",str(result))
            self.assertFalse(result["resultados"][0]["saudavel"])
