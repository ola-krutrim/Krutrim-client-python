#!/bin/sh
set -eu

test "$(command -v jupyter)" = /opt/venv/bin/jupyter
jupyter notebook --version
python -c 'import numpy, pandas; from jupyter_client.kernelspec import KernelSpecManager; KernelSpecManager().get_kernel_spec("python3")'
