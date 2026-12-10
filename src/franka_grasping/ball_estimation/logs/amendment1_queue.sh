#!/bin/bash
# Amendment 1 (docs/frozen_protocol.md §7). Waits for the knet chain (PID $1), then runs in order.
cd /home/haidar/dynamic-grasping-7dof/src/franka_grasping/ball_estimation
while kill -0 "$1" 2>/dev/null; do sleep 60; done
set -e
python3 experiments/step_3d_hindsight_any.py outputs/final_test_mismatch 3 > logs/hindsight_final_test_mismatch.log 2>&1
for f in final_test_eval_mismatch_retrain.json final_test_eval_errors_mismatch_retrain.pkl.gz; do
  [ -e outputs/${f%%.*}_v1.${f#*.} ] || cp outputs/$f outputs/${f%%.*}_v1.${f#*.}
done
rm outputs/final_test_eval_mismatch_retrain.json outputs/final_test_eval_errors_mismatch_retrain.pkl.gz  # step_5b would otherwise merge into the old file
PHYSICS=mismatch ARM=retrain  python3 experiments/step_5b_eval_final_test.py all_conds 3 > logs/final_test_retrain_amend1.log 2>&1
PHYSICS=mismatch ARM=transfer python3 experiments/step_5b_eval_final_test.py all_conds 3 > logs/final_test_transfer.log 2>&1
python3 experiments/step_3e_arms_table.py > logs/arms_table.log 2>&1
echo AMENDMENT1 DONE
