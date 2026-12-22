// Spec: components/specs/ThreadLanes.md
import React from 'react';
import {useCurrentFrame, Easing, interpolate} from 'remotion';
import {C, R, inter, mono, BORDER, SHADOW} from '../theme';
import {fillBox} from '../layout/FillProbe';
import {SearchPanel} from '../SearchPanel/SearchPanel';

const progress = (f: number, at: number, length = 18) => f < at ? 0 : interpolate(f, [at, at + length], [0, 1], {
  extrapolateLeft: 'clamp', extrapolateRight: 'clamp', easing: Easing.inOut(Easing.cubic),
});
export const ThreadLanes: React.FC<{w:number;h:number;at:number; title:string; labels:string[]; activeLabel:string; waitingLabel:string}> = ({w,h,at,title,labels,activeLabel,waitingLabel}) => {
  const f=useCurrentFrame();
  const elapsed=Math.max(0,f-at);
  const active=Math.floor(elapsed/42)%labels.length;
  return <SearchPanel w={w} h={h} title={title}>
    {labels.map((label,i)=><div key={i} style={{display:'flex',alignItems:'center',gap:18,height:85,fontFamily:mono,fontSize:34}}>
      <span>{label}</span><div style={{flex:1,height:34,background:C.bg,border:BORDER,borderRadius:R,overflow:'hidden'}}><div style={{height:'100%',background:C.accent,width:i===active?100*progress(elapsed%42,5,32)+'%':'0%'}}/></div>
      <span style={{width:150,color:i===active?C.text:C.textDim}}>{i===active?activeLabel:waitingLabel}</span>
    </div>)}
  </SearchPanel>;
};

