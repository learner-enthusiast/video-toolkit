// Spec: components/specs/VectorSpaceMiss.md
import React from 'react';
import {useCurrentFrame, Easing, interpolate} from 'remotion';
import {C, R, inter, mono, BORDER, SHADOW} from '../theme';
import {fillBox} from '../layout/FillProbe';

const progress = (f: number, at: number, length = 18) => f < at ? 0 : interpolate(f, [at, at + length], [0, 1], {
  extrapolateLeft: 'clamp', extrapolateRight: 'clamp', easing: Easing.inOut(Easing.cubic),
});
const panel: React.CSSProperties = {background: C.surface, border: BORDER, borderRadius: R, boxShadow: SHADOW, boxSizing: 'border-box'};
export const SearchField: React.FC<{
  w: number; h: number; query: string; destinations: [string,string]; at: number; land: number;
  hit?: boolean; wrongLabel?: boolean; repeatAt?: number; repeatQuery?: string; repeatDestination?: string; close?: boolean; queryTop?: number;
}> = ({w,h,query,destinations,at,land,hit=false,wrongLabel=false,repeatAt,repeatQuery,repeatDestination,close=false,queryTop=24}) => {
  const f=useCurrentFrame();
  const second=repeatAt !== undefined && f>=repeatAt;
  const start=second ? repeatAt! : at;
  const end=second ? repeatAt!+20 : land;
  const q=progress(f,start,Math.max(1,end-start));
  const first={x:w*.35,y:h*.60};
  const other={x:w*(close ? .52 : .77),y:h*(close ? .64 : .39)};
  const alternate={x:w*.57,y:h*.72};
  const target=second?alternate:hit?other:first;
  const x=w*.48+(target.x-w*.48)*q;
  const y=h*.27+(target.y-h*.27)*q;
  const settled=f>=end;
  const dots=Array.from({length:45},(_,i)=>({
    x:w*(.08+((i*37)%83)/100),y:h*(.25+((i*19)%63)/100),
  }));
  return <div style={{...panel,width:w,height:h,position:'relative',overflow:'hidden'}}>
    <div {...fillBox('text','search-query')} style={{position:'absolute',top:queryTop,left:28,right:28,padding:18,border:BORDER,borderRadius:R,fontFamily:inter,fontWeight:800,fontSize:44,color:C.text}}>
      {second ? repeatQuery ?? query : query}
    </div>
    <svg width={w} height={h} style={{position:'absolute',inset:0,pointerEvents:'none'}}>
      {h>600&&<rect x={w*.06} y={h*.22} width={w*.88} height={h*.70} rx={R} fill={C.track} opacity={.55}/>}
      {second&&<circle cx={alternate.x} cy={alternate.y} r={18} fill={C.textDim} stroke={C.accent} strokeWidth={3}/>}
      {dots.map((d,i)=><circle key={i} cx={d.x} cy={d.y} r={5} fill={C.textDim} opacity={.35}/>)}
      <path d={'M '+w*.48+' '+h*.27+' L '+x+' '+y} stroke={C.accent} strokeWidth={5} fill="none"/>
      {[first,other].map((d,i)=><circle key={i} cx={d.x} cy={d.y} r={18} fill={settled&&!second&&((hit&&i===1)||(!hit&&i===0))?C.text:C.textDim} stroke={C.accent} strokeWidth={3}/>)}
      <circle cx={x} cy={y} r={30} fill="none" stroke={C.accent} strokeWidth={5}/>
      {settled&&<text x={target.x+27} y={target.y-20} fontSize={56} fontWeight={900} fill={hit?C.text:C.accent}>{hit?'✓':'×'}</text>}
    </svg>
    {[first,other].map((d,i)=><div key={i} {...fillBox(settled&&!second&&((hit&&i===1)||(!hit&&i===0))?'payoff':'key','destination-'+i)} style={{
      position:'absolute',left:d.x,top:d.y+36,transform:'translateX(-50%)',fontFamily:mono,fontSize:44,fontWeight:700,
      color:C.text,whiteSpace:'nowrap',
    }}>{destinations[i]}</div>)}
    {wrongLabel&&settled&&!hit&&<div style={{position:'absolute',left:32,bottom:32,background:C.surface,border:'3px solid '+C.accent,borderRadius:R,padding:'12px 24px',fontSize:42,fontWeight:900,fontFamily:inter,color:C.accent}}>× WRONG RESULT</div>}
    {second&&repeatDestination&&<div {...fillBox(settled?'payoff':'key','alternate-destination')} style={{position:'absolute',left:alternate.x,top:alternate.y+28,transform:'translateX(-50%)',fontFamily:mono,fontSize:44,fontWeight:700,color:C.text,whiteSpace:'nowrap'}}>{repeatDestination}</div>}
  </div>;
};

