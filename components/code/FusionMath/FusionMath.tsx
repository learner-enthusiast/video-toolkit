// Spec: components/specs/FusionMath.md
import React from 'react';
import {useCurrentFrame, Easing, interpolate} from 'remotion';
import {C, R, inter, mono, BORDER, SHADOW} from '../theme';
import {column} from '../layout/column';
import {fillBox} from '../layout/FillProbe';
import {SourceChip} from '../SourceChip/SourceChip';

const progress = (f: number, at: number, length = 18) => f < at ? 0 : interpolate(f, [at, at + length], [0, 1], {
  extrapolateLeft: 'clamp', extrapolateRight: 'clamp', easing: Easing.inOut(Easing.cubic),
});
const panel: React.CSSProperties = {background: C.surface, border: BORDER, borderRadius: R, boxShadow: SHADOW, boxSizing: 'border-box'};
const position = (r: {x:number;y:number;w:number;h:number}): React.CSSProperties => ({
  position: 'absolute', left: r.x, top: r.y, width: r.w, height: r.h,
});

export const FusionMath: React.FC<{w:number;h:number;formulaAt:number;denominatorAt:number;sumAt:number;winsAt:number; title:string; formula:string; cards:[{label:string;rank:string;denominator:string;total:string},{label:string;rank:string;denominator:string;total:string}]; source:string;sourceCue?:string}> = ({w,h,formulaAt,denominatorAt,sumAt,winsAt,title,formula,cards,source,sourceCue})=>{
  const f=useCurrentFrame();
  const rects=column({x:0,y:0,w,h},[{h:95},{grow:1},{grow:1},{h:65}],{padX:24,padTop:24,padBottom:24,gap:20});
  const p=progress(f,winsAt,14);
  const landed=f>=winsAt+8;
  return <div style={{...panel,width:w,height:h,position:'relative'}}>
    <div {...fillBox('key','rrf-formula')} style={{...position(rects[0]),fontSize:44,fontFamily:mono,fontWeight:800,color:C.text,display:'flex',alignItems:'center',justifyContent:'center'}}>
      {f<formulaAt?title:formula}
    </div>
    {cards.map((c,i)=>{
      const start=rects[i+1],end=rects[2-i],winner=landed&&i===1,dx=(i===1?-1:1)*34*Math.sin(Math.PI*p);
      return <div key={c.label} {...fillBox(winner?'payoff':'key','fusion-'+c.label)} style={{...position({...start,x:start.x+dx,y:start.y+(end.y-start.y)*p}),...panel,background:winner?C.surface:C.track,border:winner?'3px solid '+C.text:BORDER,padding:22,display:'flex',flexDirection:'column',justifyContent:'space-around',fontFamily:mono,fontSize:38,color:C.text}}>
        <strong>{c.label}{winner?' ✓':''}</strong>
        <div>{f>=denominatorAt?c.denominator:'Ranks '+c.rank}</div>
        <strong style={{color:C.text,opacity:progress(f,sumAt+i*5,12)}}>≈ {c.total}</strong>
      </div>;
    })}
    <div style={{...position(rects[3]),display:'flex',alignItems:'center',justifyContent:'center'}}><SourceChip at={formulaAt} size={34} src={sourceCue}>{source}</SourceChip></div>
  </div>;
};

