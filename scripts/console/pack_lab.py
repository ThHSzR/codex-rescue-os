"""Exercise the two pinned releases in a private temporary directory only."""
from pathlib import Path
import shutil
import tempfile

from pack_install import ROOT, OLD_PIN, deploy, verify


def main():
    with tempfile.TemporaryDirectory() as tmp:
        home=Path(tmp).resolve()
        dest=home/"toolkit"
        shutil.copytree(ROOT/"work/toolkit26",dest)
        deploy(home,"upgrade")
        verify(dest)
        deploy(home,"rollback")
        verify(dest,OLD_PIN)
        verify(home/"toolkit.stage27")
        (dest/"bin/ddrescue").write_text("invalid")
        try:
            deploy(home,"upgrade")
        except ValueError:
            if (dest/"bin/ddrescue").read_text()!="invalid" or (home/"toolkit.stage26").exists():
                raise AssertionError("Unexpected change before authorization")
        else:
            raise AssertionError("Invalid input accepted")
        print("upgrade, rollback and tamper rejection OK")


if __name__=="__main__":
    main()
