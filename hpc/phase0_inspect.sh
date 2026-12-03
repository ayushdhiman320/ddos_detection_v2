#!/usr/bin/env bash
# Read-only Phase 0 inspection for the UPES COEAI HPC environment.
# Prints to stdout only. It does not read CSV contents or create/modify files.

set +e

section() {
  printf '\n===== %s =====\n' "$1"
}

section "Host and account"
date -Is 2>/dev/null || date
hostname
id
uname -a
printf 'HOME=%s\nPWD=%s\n' "$HOME" "$PWD"
df -h "$HOME" 2>&1

section "Project and dataset path metadata"
for path in "$HOME/ayushminor" "$HOME/ayushminor/dataset" "$HOME/ayushminor/ddos_detection_v2"; do
  if [ -e "$path" ]; then
    ls -ld "$path"
  else
    printf 'MISSING: %s\n' "$path"
  fi
done

dataset="$HOME/ayushminor/dataset"
if [ -d "$dataset" ]; then
  printf '\nCSV inventory (path, bytes, modification time; file contents are not read):\n'
  find "$dataset" -type f -iname '*.csv' -printf '%P\t%s\t%TY-%Tm-%TdT%TH:%TM:%TS\n' 2>&1 | sort
fi

section "Modules and Conda"
if type module >/dev/null 2>&1; then
  module --version 2>&1
  module -t avail 2>&1 | head -n 100
else
  echo "Environment Modules command unavailable in this shell."
fi
command -v conda 2>/dev/null || true
if command -v conda >/dev/null 2>&1; then
  conda env list 2>&1
fi
if [ -x /home/soft/anaconda3/bin/conda ]; then
  /home/soft/anaconda3/bin/conda env list 2>&1
fi

section "Python and PyTorch in the current environment"
command -v python 2>/dev/null || true
python --version 2>&1
python -c 'import sys; print("python_executable:", sys.executable); import torch; print("torch:", torch.__version__); print("torch_cuda:", torch.version.cuda); print("cuda_available:", torch.cuda.is_available()); print("gpu_count:", torch.cuda.device_count()); print("gpu_names:", [torch.cuda.get_device_name(i) for i in range(torch.cuda.device_count())])' 2>&1

section "Documented pytorch-gpu environment (if present)"
env_python=/home/soft/anaconda3/envs/pytorch-gpu/bin/python
if [ -x "$env_python" ]; then
  "$env_python" --version 2>&1
  "$env_python" -c 'import sys; print("python_executable:", sys.executable); import torch; print("torch:", torch.__version__); print("torch_cuda:", torch.version.cuda); print("cuda_available:", torch.cuda.is_available()); print("gpu_count:", torch.cuda.device_count()); print("gpu_names:", [torch.cuda.get_device_name(i) for i in range(torch.cuda.device_count())])' 2>&1
else
  printf 'Not found: %s\n' "$env_python"
fi

section "GPU visibility"
if command -v nvidia-smi >/dev/null 2>&1; then
  nvidia-smi -L 2>&1
  nvidia-smi --query-gpu=name,memory.total,driver_version --format=csv 2>&1
else
  echo "nvidia-smi unavailable on this node."
fi

section "PBS client and visible queues"
for command_name in qsub qstat qdel pbsnodes; do
  command -v "$command_name" 2>/dev/null || true
done
if command -v qstat >/dev/null 2>&1; then
  qstat -Q 2>&1
  qstat -Bf 2>&1
  qstat -Qf gpu 2>&1
  qstat -Qf workq 2>&1
fi
if command -v quota >/dev/null 2>&1; then
  quota -s 2>&1
else
  echo "quota command unavailable; account quota remains unverified."
fi

section "End of read-only inspection"
echo "No files were written or changed by this script."
