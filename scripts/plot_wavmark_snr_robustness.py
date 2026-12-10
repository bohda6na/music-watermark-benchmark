"""WavMark benchmark plots from the actual strength-sweep and extra-attacks CSVs.

Run from repo root:
  python scripts/plot_wavmark_snr_robustness.py

Input files:
  results/wavmark_strength_sweep.csv
  results/wavmark_extra_attacks.csv

Output files:
  plots/wavmark_strength_snr.png and .pdf
  plots/wavmark_extra_attacks_snr.png and .pdf
"""
from pathlib import Path
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt

ROOT = Path(__file__).resolve().parents[1]
RESULTS = ROOT / 'results'
PLOTS = ROOT / 'plots'
PLOTS.mkdir(exist_ok=True)

strength = pd.read_csv(RESULTS / 'wavmark_strength_sweep.csv')
extra = pd.read_csv(RESULTS / 'wavmark_extra_attacks.csv')
strength = strength.loc[strength['duration_seconds'] == 30].copy()
extra = extra.loc[extra['duration_seconds'] == 30].copy()

# Figure 1: actual strength-sweep. Only the "no attack" condition was
# measured for three strengths: plotting other attacks at 3 strengths
# would fabricate missing observations.
summary = (strength.groupby('strength_scale', as_index=False)
           .agg(mean_snr=('snr','mean'), success=('detected','mean'), n=('track_id','size'))
           .sort_values('mean_snr'))
fig, ax = plt.subplots(figsize=(8,5))
ax.plot(summary['mean_snr'],summary['success'], '-o', linewidth=2.5, markersize=9, label='WavMark · no attack')
for r in summary.itertuples(index=False):
    ax.annotate(f'α={r.strength_scale:g}  ({int(r.success*r.n)}/{r.n})',
                (r.mean_snr,r.success), xytext=(0, -23 if r.strength_scale==1.5 else 10),
                textcoords='offset points', ha='center', fontsize=9)
ax.set(title='WavMark: robustness vs embedding SNR (strength sweep)',
       xlabel='Mean embedding SNR (dB)  ·  right = weaker watermark',
       ylabel='Message detected (fraction)')
ax.set_ylim(0,1.1);ax.grid(alpha=.25);ax.legend(loc='lower left')
fig.tight_layout()
for ext in ('png','pdf'): fig.savefig(PLOTS/f'wavmark_strength_snr.{ext}', dpi=220)
plt.close(fig)

# Figure 2: extra attacks are ONLY at α=1.0. The SNR differences on X
# come from different source tracks, not different embedding strengths.
# Group tracks into SNR quantiles to show success rate by track SNR.
CASES = [
    ('pitch_fine','-0.1st','Pitch −0.1 st'),
    ('combo','mp3_64+noise_20','MP3 64 + noise 20 dB'),
    ('combo','pitch0.5st+mp3_128','Pitch + MP3 128'),
    ('combo','stretch1.05x+noise_30','Stretch 1.05× + noise 30 dB'),
    ('combo','lowpass3k+aac_64','Low-pass 3 kHz + AAC 64'),
    ('overwrite','second_message_5a3c','Overwrite (old message)'),
]
fig, axes = plt.subplots(2,3,figsize=(15,8),sharex=True,sharey=True)
for ax,(attack,params,title) in zip(axes.flat,CASES):
    sub = extra[(extra['attack']==attack)&(extra['params']==params)].copy()
    if sub.empty: raise ValueError(f'Missing attack data: {attack}, {params}')
    # Original-message detection is the comparable target for all six cases.
    sub['q'] = pd.qcut(sub['snr'], q=5, duplicates='drop')
    pts = sub.groupby('q', observed=True).agg(x=('snr','mean'),y=('original_message_detected','mean'),n=('track_id','size')).sort_values('x')
    ax.plot(pts['x'], pts['y'], '-o', lw=2, ms=7)
    ax.set_title(title)
    ax.set_ylim(-0.05,1.05);ax.grid(alpha=.25)
    ax.text(.05,.07,f'Overall: {sub.original_message_detected.mean():.1%}  (n={len(sub)})',transform=ax.transAxes,fontsize=9)
for ax in axes[-1,:]:ax.set_xlabel('Mean embedding SNR by track group (dB)')
for ax in axes[:,0]:ax.set_ylabel('Original message detected (fraction)')
fig.suptitle('WavMark: attack robustness by track SNR (α=1.0 for ALL attacks)\n'
             'Points are 5 track-SNR groups, NOT a strength sweep',fontsize=14)
fig.tight_layout(rect=(0,0,1,.92))
for ext in ('png','pdf'):fig.savefig(PLOTS/f'wavmark_extra_attacks_snr.{ext}', dpi=220)
plt.close(fig)

print('Wrote plots/wavmark_strength_snr.{png,pdf}')
print('Wrote plots/wavmark_extra_attacks_snr.{png,pdf}')
print('Strength sweep:\n',summary.to_string(index=False))
