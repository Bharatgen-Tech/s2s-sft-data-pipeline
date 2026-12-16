"""Print the N GPUs with the most free memory, comma-separated (some GPUs on this cluster are used outside Slurm)."""
import sys
import torch
n = int(sys.argv[1]) if len(sys.argv) > 1 else 2
free = [torch.cuda.mem_get_info(i)[0] for i in range(torch.cuda.device_count())]
for i, f in enumerate(free):
    print(f"GPU {i}: {f / 2**30:.0f} GiB free", file=sys.stderr)
print(",".join(str(i) for i in sorted(range(len(free)), key=free.__getitem__, reverse=True)[:n]))
