"""Shrinks the picture-reading part of Qwen3.5 2B from 16-bit to 8-bit. Apache 2.0, changed: smaller numbers only."""
import sys, numpy as np, gguf
from gguf import GGMLQuantizationType as Q, GGUFValueType as V
r = gguf.GGUFReader(sys.argv[1]); w = gguf.GGUFWriter(sys.argv[2], 'clip')
for k, f in r.fields.items():
    if k.startswith('GGUF.') or k == 'general.architecture': continue
    t = f.types[0]; v = f.contents()
    if k == 'general.file_type': v = 7
    w.add_key_value(k, v, t, f.types[1] if t == V.ARRAY else None)
n = 0
for t in r.tensors:
    d = t.data; shape = [int(x) for x in t.shape]
    if t.tensor_type in (Q.F16, Q.BF16, Q.F32) and len(shape) == 2 and shape[0] % 32 == 0 and min(shape) >= 256 and t.name.endswith('.weight') and 'position' not in t.name and 'patch' not in t.name:
        a = gguf.quants.dequantize(d, t.tensor_type).reshape(shape[::-1]).astype(np.float32); w.add_tensor(t.name, gguf.quants.quantize(a, Q.Q8_0), raw_dtype=Q.Q8_0); n += 1
    elif t.tensor_type == Q.F32 or t.tensor_type == Q.F16: w.add_tensor(t.name, np.array(d))
    else: w.add_tensor(t.name, gguf.quants.dequantize(d, t.tensor_type).reshape(shape[::-1]).astype(np.float16))
w.write_header_to_file(); w.write_kv_data_to_file(); w.write_tensors_to_file(); w.close(); print('made 8-bit:', n, 'of', len(r.tensors))
