#!/usr/bin/python3
"""denoise helper run outside Blender (pyoidn and Blender's own TBB do not share a process):
python3 oidn_npy.py in.npz out.npy"""
import sys, numpy as np, pyoidn
d = np.load(sys.argv[1])
out = pyoidn.denoise(np.ascontiguousarray(d["color"]), np.ascontiguousarray(d["albedo"]),
                     np.ascontiguousarray(d["normal"]), hdr=True)
np.save(sys.argv[2], out)
