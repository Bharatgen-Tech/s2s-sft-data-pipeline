#!/bin/bash
# Start Fish Drama 3 (vllm-omni) on every GPU of a node: ports 8030-8037, one server per GPU, docker only, label owner=dhruv.patil.
# Bundle on fsx (venv + uv python + model) is mounted at the paths the venv was built with. Usage: start_drama_node.sh IP
ip=$1; B=/fsx/speech_data/team_folders/dhruv.patil/drama3_bundle; H=/nvme/dhruv.patil_text_data/multidomain_night
echo "$(date '+%H:%M') $ip drama starting"
ssh -n -o BatchMode=yes $ip "docker rm -f dhruv.patil-drama3 >/dev/null 2>&1; docker run -d --name dhruv.patil-drama3 --label owner=dhruv.patil --gpus all --network host --ipc host \
  -v /fsx:/fsx -v $B/venvs/drama3_033:/nvme/dhruv_models/venvs/drama3_033:ro -v $B/uvpy/cpython-3.12.16-linux-x86_64-gnu:/root/.local/share/uv/python/cpython-3.12-linux-x86_64-gnu:ro -v $B/uvpy/cpython-3.12.16-linux-x86_64-gnu:/root/.local/share/uv/python/cpython-3.12.16-linux-x86_64-gnu:ro -v $B/hf:/hf:ro \
  -e HF_HOME=/hf -e HF_HUB_OFFLINE=1 --entrypoint bash vllm/vllm-openai:latest -c 'for g in 0 1 2 3 4 5 6 7; do CUDA_VISIBLE_DEVICES=\$g /nvme/dhruv_models/venvs/drama3_033/bin/vllm serve fishaudio/drama-3 --omni --port \$((8030+g)) > /tmp/drama_\$g.log 2>&1 & sleep 20; done; wait'" >/dev/null || { echo "$ip docker run failed"; exit 1; }
for i in $(seq 1 90); do n=0; for g in 0 1 2 3 4 5 6 7; do curl -s -m 3 http://$ip:$((8030+g))/v1/models | grep -q drama && n=$((n+1)); done
  [ $n -eq 8 ] && { echo "$(date '+%H:%M') $ip drama up (8)"; for g in 0 1 2 3 4 5 6 7; do echo "http://$ip:$((8030+g))"; done >> $H/drama_urls.txt; sort -u -o $H/drama_urls.txt $H/drama_urls.txt; exit 0; }
  sleep 20; done; echo "$(date '+%H:%M') $ip drama only $n/8 up after 30 min"; ssh -n $ip 'docker exec dhruv.patil-drama3 tail -5 /tmp/drama_0.log'
