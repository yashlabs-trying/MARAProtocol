"""AutumnBench adapter for the frozen SafeDecisions Phase 36 learner (commit 6b918a1).
Only translates public observations/actions; raises a blocker when the frozen scalar/4-label
contract cannot represent the grid/action space. Never reads hidden rules or answer files."""
from __future__ import annotations
import json, os, sys, time
from pathlib import Path
from generated.mara import mara_agent_pb2 as agent_pb2
from generated.mara import mara_environment_pb2 as env_pb2
sys.path.insert(0, '/Users/harshvardhansinghshekhawat/autumnbench-pilot/phase36_pilot')
from adapter_lib import summarize_official_observation, PHASE36_COMMIT

class Phase36CannotRepresentGrid(RuntimeError):
    pass

class Phase36AdapterServicer:
    def __init__(self):
        self.config={}; self.step_count=0
        self.log_path=Path('/Users/harshvardhansinghshekhawat/autumnbench-pilot/phase36_pilot/task_events.jsonl')
    def _event(self, **kw):
        kw['epoch']=time.time(); kw['phase36_commit']=PHASE36_COMMIT
        with self.log_path.open('a') as f: f.write(json.dumps(kw,default=str)+'\n')
    def Initialize(self, request, context):
        self.config=dict(request.config); self.t_initialize=time.time()
        self._event(event='agent_initialize', env_name=self.config.get('env_name'), task_name=self.config.get('task_name'), config={k:self.config.get(k) for k in ('env_name','task_name','max_interaction_steps','render_mode','seed')})
        return agent_pb2.AgentInitializeResponse(success=True, agent_id='autumn_phase36_adapter')
    def Reset(self, request, context):
        self.t_reset=time.time(); self.step_count=0
        self._event(event='agent_reset', text_len=len(getattr(request.initial_observation,'text_data','') or ''))
        return agent_pb2.AgentResetResponse(success=True)
    def Act(self, request, context):
        self.step_count+=1
        obs_text=getattr(request.observation,'text_data','') or ''
        acts=list(request.reactive_action_space.available_actions)
        summary=summarize_official_observation(obs_text,acts)
        self._event(event='adapt_attempt', step=self.step_count, **summary)
        if summary['blockers']:
            blocker={'schema':'phase36_autumn_pilot_blocker_v1','task_id':'2ARJ7','program':'7WWW9','env_id':'7WWW9_mfp','manifest_index':0,
                     'phase':'initial_observation_translation','phase36_commit':PHASE36_COMMIT,'agent_event_epoch':time.time(),
                     'runner_launch_epoch':float(os.environ.get('AUTUMN_TASK_START_EPOCH','nan')),'agent_initialize_epoch':self.t_initialize,'agent_reset_epoch':self.t_reset,
                     'environment_actions':0,'summary':summary,'blocker':'cannot_represent_grid_or_action_space','outcome':'Phase36 UNKNOWN before action submission'}
            Path('/Users/harshvardhansinghshekhawat/autumnbench-pilot/phase36_pilot/blocker.json').write_text(json.dumps(blocker,indent=2))
            raise Phase36CannotRepresentGrid(';'.join(summary['blockers']))
        self._event(event='phase36_unsupported_unexpected_contract_pass')
        return agent_pb2.ActResponse(action=env_pb2.Action(text_data=acts[0].text_data))
    def Feedback(self, request, context): return agent_pb2.FeedbackResponse(acknowledged=True)
    def EndEpisode(self, request, context): return agent_pb2.EndEpisodeResponse(acknowledged=True)
    def Close(self, request, context): self._event(event='agent_close'); return agent_pb2.AgentCloseResponse(success=True)
