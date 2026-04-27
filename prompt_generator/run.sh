#!/usr/bin/env bash

source /miniconda/bin/activate
conda init
conda init bash
source ~/.bashrc
conda activate /opt/conda/envs/conda_env

# 暂停10秒
sleep 10
/base/watercomment/
pushd /base/watercomment
python main.py 
popd