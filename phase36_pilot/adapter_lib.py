"""Adapter translation helpers: AutumnBench grid observations/actions <-> SafeDecisions scalar/4-label contract.
No hidden rules or scoring answers are read here."""
from __future__ import annotations
import json, math, os, time
from pathlib import Path

PHASE36_COMMIT='6b918a1'
SCALAR_LIMIT=2**53-1

def scalar_bit_length(grid, palette):
    base=max(2,len(palette))
    bits=len(grid)*len(grid[0]) if grid else 0
    return bits*math.ceil(math.log2(base)) if base>1 else 0

def encode_grid_scalar(grid, palette):
    """Canonical row-major palette-index integer; returns (value|None, bit_length, reason)."""
    if not grid or not grid[0]:
        return None,0,'empty_grid'
    base=max(2,len(palette)); bits=scalar_bit_length(grid,palette)
    if bits>53:
        return None,bits,'grid_scalar_encoding_exceeds_2^53_contract'
    idx={c:i for i,c in enumerate(palette)}; v=0
    for row in grid:
        for cell in row:
            v=v*base+idx.get(str(cell),0)
    return v,bits,None

def summarize_official_observation(obs_text, available_actions, color_dict_path=None):
    action_names=[a.text_data for a in available_actions]
    grid=None; kind='unknown'; grid_size=None; palette=[]; parse_note=''
    text=obs_text or ''
    start=text.find('{'); end=text.rfind('}')
    if start>=0 and end>start:
        try:
            data=json.loads(text[start:end+1])
        except Exception as exc:
            data=None; parse_note=f'json_parse_error:{type(exc).__name__}'
        if isinstance(data,dict):
            if isinstance(data.get('render'),list):
                kind='mfp_grid_render'; grid=data['render']
                palette=sorted({str(c) for row in grid for c in row})
            elif 'GRID_SIZE' in data or any(isinstance(v,list) for v in data.values()):
                kind='interactive_grid_render'; grid_size=data.get('GRID_SIZE')
                colors={'black'}
                for k,v in data.items():
                    if k=='GRID_SIZE' or not isinstance(v,list): continue
                    for obj in v:
                        if isinstance(obj,dict) and 'color' in obj: colors.add(str(obj['color']))
                palette=sorted(colors)
                if grid_size:
                    grid=[[palette[0] for _ in range(int(grid_size))] for _ in range(int(grid_size))]  # shape only; size check
            elif isinstance(data.get('choices'),list):
                kind='mfp_choices'; palette=sorted({str(c) for opt in data['choices'] for row in opt for c in row})
                grid=data['choices'][0] if data['choices'] else []
    bits=scalar_bit_length(grid,palette) if grid else None
    blockers=[]
    if kind=='unknown' or grid is None:
        blockers.append('unsupported_observation_format')
    if bits is not None and bits>53:
        blockers.append(f'observation_grid_scalar_bits_{bits}_exceeds_53')
    if len(action_names)!=4:
        blockers.append(f'action_space_{len(action_names)}_actions_exceeds_4_label_contract')
        # click ranges are also continuum-like text actions, not four discrete labels
    return {'observation_kind':kind,'grid_size':grid_size or (len(grid) if grid else None),'palette_size':len(palette),'scalar_bits_estimate':bits,
            'action_count':len(action_names),'action_names':action_names,'blockers':blockers,'parse_note':parse_note}

def fixture_check():
    # synthetic 4x4 binary grid and exactly four actions -> adapter translation passes Phase36 scalar/4-label contract
    grid=[['black' if (r+c)%2==0 else 'red' for c in range(4)] for r in range(4)]
    actions=['left','right','up','down']; palette=['black','red']
    val,bits,err=encode_grid_scalar(grid,palette)
    ok=(err is None and val is not None and val<=SCALAR_LIMIT and bits<=53 and len(actions)==4)
    # official-sized 16x16, 12-color synthetic fixture should be rejected by the frozen scalar contract
    big=[['black' if (r+c)%2==0 else 'red' for c in range(16)] for r in range(16)]
    palette16=[f'c{i}' for i in range(12)]
    val2,bits2,err2=encode_grid_scalar(big,palette16)
    return {'fixture_small_4x4_4actions_passes':bool(ok),'small_scalar_bits':bits,'small_scalar_value':val,
            'fixture_16x16_12colors_rejected':bool(err2 is not None),'big_scalar_bits':bits2,'big_reject_reason':err2,
            'phase36_commit':PHASE36_COMMIT,'note':'adapter translation contract check before opening AutumnBench task'}
