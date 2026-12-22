// Spec: components/specs/RankedList.md
import React from 'react';
import {useCurrentFrame, Easing, interpolate} from 'remotion';
import {C, R, inter, mono, BORDER, SHADOW} from '../theme';
import {column} from '../layout/column';
import {fillBox} from '../layout/FillProbe';

const progress = (f: number, at: number, length = 18) => f < at ? 0 : interpolate(f, [at, at + length], [0, 1], {
  extrapolateLeft: 'clamp', extrapolateRight: 'clamp', easing: Easing.inOut(Easing.cubic),
});
const panel: React.CSSProperties = {background: C.surface, border: BORDER, borderRadius: R, boxShadow: SHADOW, boxSizing: 'border-box'};
const position = (r: {x:number;y:number;w:number;h:number}): React.CSSProperties => ({
  position: 'absolute', left: r.x, top: r.y, width: r.w, height: r.h,
});

export type RankItem={id:string;label:string;rank:number;score?:string;at?:number};
export const RankRows: React.FC<{w:number;h:number;title:string;items:RankItem[];omittedAt?:number; omittedRank?:number;hideScoresAt?:number;winner?:string;winAt?:number}> = ({w,h,title,items,omittedAt=Infinity,omittedRank=9,hideScoresAt=Infinity,winner,winAt=Infinity})=>{
  const f=useCurrentFrame();
  const sorted=items.filter(item=>item.rank<omittedRank||f>=omittedAt).sort((a,b)=>a.rank-b.rank);
  const final=winner?[...sorted.filter(x=>x.id===winner),...sorted.filter(x=>x.id!==winner)]:sorted;
  const rowH=Math.min(100,(h-110)/sorted.length);
  const rects=column({x:0,y:0,w,h},[{h:70},...sorted.map(()=>({h:rowH-12}))],{padX:18,padTop:14,padBottom:0,gap:12});
  return <div style={{...panel,width:w,height:h,position:'relative'}}>
    <div style={{...position(rects[0]),fontFamily:inter,fontSize:39,fontWeight:800,color:C.text,display:'flex',alignItems:'center'}}>{title}</div>
    {sorted.map((item,i)=>{
      const r=rects[i+1]; const dest=rects[final.indexOf(item)+1];
      const p=progress(f,winAt,22); const good=f>=winAt&&item.id===winner;
      return <div key={item.id} {...fillBox(good?'payoff':'key','rank-'+item.id)} style={{...position({...r,y:r.y+(dest.y-r.y)*p}),opacity:item.at!==undefined&&f<item.at?0:1,display:'flex',alignItems:'center',gap:12,padding:'0 18px',background:C.track,border:good?'3px solid '+C.text:BORDER,borderRadius:R,boxSizing:'border-box',fontSize:36,fontFamily:mono,color:C.text}}>
        <strong style={{color:good?C.text:C.accent}}>{item.rank===omittedRank?'… '+omittedRank:f>=winAt&&winner?final.indexOf(item)+1:item.rank}</strong><span style={{flex:1}}>{item.label}</span>
        {f<hideScoresAt&&item.score&&<span>{item.score}</span>}{good&&<strong>✓</strong>}
      </div>;
    })}
  </div>;
};

