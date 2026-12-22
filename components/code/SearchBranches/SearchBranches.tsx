// Spec: components/specs/SearchBranches.md
import React from 'react';
import {useCurrentFrame, Easing, interpolate} from 'remotion';
import {C, R, inter, mono, BORDER, SHADOW} from '../theme';
import {fillBox} from '../layout/FillProbe';
import {SearchPanel} from '../SearchPanel/SearchPanel';

const progress = (f: number, at: number, length = 18) => f < at ? 0 : interpolate(f, [at, at + length], [0, 1], {
  extrapolateLeft: 'clamp', extrapolateRight: 'clamp', easing: Easing.inOut(Easing.cubic),
});
const panel: React.CSSProperties = {background: C.surface, border: BORDER, borderRadius: R, boxShadow: SHADOW, boxSizing: 'border-box'};
export const SearchBranches: React.FC<{w:number;h:number;at:number;search:number;merge:number;hit:number;miss?:number;multi?:boolean; title:string; query:string; entries:string[]; results:string[]; mergeLabel:string; payoff?:string}> = ({w,h,at,search,merge,hit,miss=hit,multi=false,title,query,entries,results,mergeLabel,payoff})=>{
  const f=useCurrentFrame();
  return <SearchPanel w={w} h={h} title={title}>
    <div style={{display:'flex',justifyContent:'center',fontSize:34,fontWeight:800}}>{query}</div>
    <div style={{display:'flex',gap:12,flex:1,alignItems:'stretch'}}>
      {entries.map((entry,i)=><div key={entry} style={{flex:1,minWidth:0,display:'flex',flexDirection:'column',alignItems:'center',justifyContent:'space-around',opacity:multi?progress(f,at+i*5,12):f>=at?1:.55}}>
        <div {...fillBox('key','branch-'+i)} style={{...panel,background:C.track,width:'100%',minHeight:multi?120:100,padding:12,fontSize:multi?34:36,fontWeight:700,textAlign:'center',display:'grid',placeItems:'center'}}>{entry}</div>
        <div style={{height:65,width:4,background:C.accent,transform:'scaleY('+progress(f,search+i*5,20)+')',transformOrigin:'top'}}/>
        <div {...fillBox(f>=hit&&i>0?'payoff':'key','result-'+i)} style={{...panel,background:f>=hit&&i>0?C.accentSoft:C.track,width:'100%',minHeight:110,padding:12,fontSize:36,textAlign:'center',display:'grid',placeItems:'center',opacity:progress(f,search+i*5+12,12),color:f>=miss&&i===0?C.textDim:C.text,border:f>=hit&&i>0?'3px solid '+C.text:BORDER}}>{results[i]}{i===0&&f>=miss?' ×':i>0&&f>=hit+(i-1)*5?' ✓':''}</div>
        {!multi&&<div style={{height:55,width:4,background:C.accent,transform:'scaleY('+progress(f,merge+i*5,18)+')',transformOrigin:'top'}}/>}
      </div>)}
    </div>
    {multi&&<svg width="100%" height={72} viewBox="0 0 804 72" preserveAspectRatio="none">{[134,402,670].map((x,i)=><path key={x} d={`M ${x} 0 L ${x} 25 L 402 68`} stroke={f>=miss&&i===0?C.textDim:C.accent} strokeWidth={5} fill="none" pathLength={1} strokeDasharray={1} strokeDashoffset={1-progress(f,merge+i*5,18)}/>)}</svg>}
    <div {...fillBox('key','shared-fusion')} style={{...panel,textAlign:'center',padding:18,fontSize:38,fontWeight:800,opacity:progress(f,merge,18)}}>{mergeLabel}{multi&&payoff&&f>=hit&&<div {...fillBox('payoff','merged-result')} style={{fontSize:38,color:C.text,marginTop:8}}>✓ {payoff}</div>}</div>
  </SearchPanel>;
};
