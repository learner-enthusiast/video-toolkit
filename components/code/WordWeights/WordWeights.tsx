// Spec: components/specs/WordWeights.md
import React from 'react';
import {useCurrentFrame, Easing, interpolate} from 'remotion';
import {C, R, inter, mono, BORDER, SHADOW} from '../theme';
import {fillBox} from '../layout/FillProbe';
import {SearchPanel, SearchRow} from '../SearchPanel/SearchPanel';

const progress = (f: number, at: number, length = 18) => f < at ? 0 : interpolate(f, [at, at + length], [0, 1], {
  extrapolateLeft: 'clamp', extrapolateRight: 'clamp', easing: Easing.inOut(Easing.cubic),
});
export const WordWeights: React.FC<{w:number;h:number;at:number;rare:number;top:number; title:string; words:string[]; focus:number; result:string}> = ({w,h,at,rare,top,title,words,focus,result}) => {
  const f=useCurrentFrame();
  return <SearchPanel w={w} h={h} title={title}>
    {words.map((word,i)=><div key={word} style={{display:'flex',alignItems:'center',gap:24,opacity:progress(f,at+i*5,12),height:72}}>
      <span style={{width:200,fontFamily:mono,fontSize:36}}>{word}</span>
      <div style={{flex:1,height:24,background:C.bg,borderRadius:R}}><div style={{height:'100%',width:(i===focus?18+76*progress(f,rare,24):16+i*4)+'%',background:C.accent,borderRadius:R}}/></div>
    </div>)}
    <SearchRow at={top} good>{result}</SearchRow>
  </SearchPanel>;
};

