"""ncwe_library (r44): put the models of a library zip (ncwe_package.py) into NCWE Studio's library on this PC.

  python3 ncwe_library.py <models.zip> <CustomMeshes folder> <Materials folder>

Only adds: a model or texture that is already there is left as it is (their names are made from what is in them)."""
import os
import sys
import zipfile


def install(zf, meshes, materials, log=print):
    new = old = tex = 0
    with zipfile.ZipFile(zf) as z:
        ids = sorted({n.split("/")[1] for n in z.namelist() if n.startswith("meshes/")})
        for i in ids:
            d = os.path.join(meshes, i)
            if os.path.exists(os.path.join(d, "custom.json")):
                old += 1
                continue
            for n in z.namelist():
                if not n.startswith("meshes/%s/" % i) or n.endswith("custom.json"):
                    continue
                f = os.path.join(d, *n.split("/")[2:])
                os.makedirs(os.path.dirname(f), exist_ok=True)
                with open(f, "wb") as o:
                    o.write(z.read(n))
            for sub in ("textures", "source", "cooked"):
                os.makedirs(os.path.join(d, sub), exist_ok=True)
            with open(os.path.join(d, "custom.json"), "wb") as o:          # last: a half-written model never shows
                o.write(z.read("meshes/%s/custom.json" % i))
            new += 1
        for n in z.namelist():
            if n.startswith("materials/"):
                f = os.path.join(materials, "textures", n.split("/")[1])
                if not os.path.exists(f):
                    os.makedirs(os.path.dirname(f), exist_ok=True)
                    with open(f, "wb") as o:
                        o.write(z.read(n))
                    tex += 1
    log("library: %d new models, %d already there, %d new textures" % (new, old, tex))
    return new, old, tex


if __name__ == "__main__":
    install(*sys.argv[1:4])
