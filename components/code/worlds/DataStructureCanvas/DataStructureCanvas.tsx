// Spec: components/specs/DataStructureCanvas.md. Data structures as a world: arrays, lists, trees, graphs, hash maps,
// stacks and queues; pointers that slide, compare/swap arcs, visited/active states, a step counter, and the current
// code line in a mini CodeMorph so code and structure move together. Needs scaffold --code.
import React from 'react';
import {useCurrentFrame} from 'remotion';
import {C, R, BORDER, SHADOW, inter, mono, accentA, accent2A} from '../../theme';
import {draw, ease, popIn, enter, sp, bump} from '../../anim';
import {WorldStage, type WorldProps} from '../_base/WorldStage';
import {FRAMES_9x16_TEXT, type Box} from '../_base/framing';
import {edgePath, pathLength} from '../_base/paths';
import {Badge} from '../_base/bits';
import {CodePane, codeHeight, type CodePaneProps} from '../CodeMorph/CodePane';
import {CELL, cellSize, placePointer, slotPos, stateAtFrame, structureBox, swapPos, swapReach, titleRise, type DsData, type DsItem, type DsState, type DsStructure, type Mark} from './model';

export type {DsData, DsStructure, DsItem, DsStep, DsOp, Mark, DsKind} from './model';

export type DataStructureCanvasProps = WorldProps & {
  data: DsData;
  /** the mini code pane, at (x, y) in the world; its `current` keys drive the highlighted line */
  code?: CodePaneProps & {x: number; y: number};
  /** the step counter's word (default "Step"); false hides it */
  stepLabel?: string | false;
  hud?: React.ReactNode;
};

const itemPos = (s: DsStructure, item: DsItem, st: DsState, f: number) => {
  const to = slotPos(s, s.items[st.slot[item.id]], st.slot[item.id]);
  const m = st.moves[item.id];
  let p = to;
  if (m && f < m.at + m.dur) {
    const from = slotPos(s, s.items[m.from], m.from);
    const reach = swapReach(s.kind, from, to, Math.abs(m.from - st.slot[item.id]) === 1);
    // swap: both step out of line, pass, and step back (swapPos eases each leg)
    p = swapPos(from, to, (f - m.at) / m.dur, reach, m.lift);
  }
  let y = 0;
  const c = st.comparing[item.id];
  if (c && f < c.at + c.dur) y -= Math.sin(Math.PI * Math.min(1, (f - c.at) / c.dur)) * 30;
  return {x: p.x, y: p.y + y};
};

/** 1 normally, 0 while a swap in this structure is under way: indices and pointers step back for the passing boxes */
const quiet = (s: DsStructure, st: DsState, f: number) => {
  const busy = s.items.map((i) => st.moves[i.id]).filter((m) => m && f >= m.at && f < m.at + m.dur);
  return busy.length ? Math.min(...busy.map((m) => 1 - Math.min(ease(f, m!.at, m!.at + 5), ease(f, m!.at + m!.dur - 5, m!.at + m!.dur, 1, 0)))) : 1;
};

const markLook = (mark: Mark, comparing: boolean) => {
  if (comparing) return {border: C.accent2, fill: C.surface, text: C.text, shadow: `0 0 0 8px ${accent2A(0.28)}`, opacity: 1};
  if (mark === 'active') return {border: C.accent2, fill: C.surface, text: C.text, shadow: `0 0 0 8px ${accent2A(0.28)}`, opacity: 1};
  if (mark === 'visited') return {border: C.accent, fill: C.tint, text: C.text, shadow: SHADOW, opacity: 1};
  if (mark === 'found') return {border: C.accent, fill: C.accent, text: C.onAccent, shadow: `0 0 0 10px ${accentA(0.3)}`, opacity: 1};
  if (mark === 'dim') return {border: C.textDim, fill: C.mute, text: C.textDim, shadow: 'none', opacity: 0.55};
  return {border: C.line, fill: C.surface, text: C.text, shadow: SHADOW, opacity: 1};
};

const Cell: React.FC<{s: DsStructure; item: DsItem; st: DsState; f: number}> = ({s, item, st, f}) => {
  if ((item.at !== undefined && f < item.at) || (item.out !== undefined && f >= item.out)) return null;
  const size = cellSize(s.kind);
  const p = itemPos(s, item, st, f);
  const c = st.comparing[item.id];
  const m = st.marks[item.id];
  const look = markLook(m?.mark ?? 'none', Boolean(c && f < c.at + c.dur));
  const round = s.kind === 'tree' || s.kind === 'graph';
  const inset = s.kind === 'array' ? 7 : s.kind === 'queue' || s.kind === 'stack' ? 8 : 0;
  return (
    <div style={{position: 'absolute', left: p.x + inset, top: p.y + inset, width: size.w - inset * 2, height: size.h - inset * 2}}>
      <div style={{width: '100%', height: '100%', ...popIn(f, item.at ?? -100, item.out ?? 1e9)}}>
        <div style={{width: '100%', height: '100%', boxSizing: 'border-box', borderRadius: round ? 999 : R, border: `4px solid ${look.border}`, background: look.fill, boxShadow: look.shadow, opacity: look.opacity, display: 'flex', alignItems: 'center', justifyContent: 'center', gap: 10, transform: `scale(${m ? bump(f, m.at) : 1})`}}>
          {item.key !== undefined && <span style={{fontFamily: mono, fontWeight: 500, fontSize: 30, color: C.textDim}}>{item.key}:</span>}
          <span style={{fontFamily: mono, fontWeight: 700, fontSize: 44, color: look.text, fontVariantLigatures: 'none'}}>{item.value}</span>
        </div>
      </div>
    </div>
  );
};

const Links: React.FC<{s: DsStructure; st: DsState; f: number}> = ({s, st, f}) => {
  const size = cellSize(s.kind);
  const box = (it: DsItem): Box => ({...itemPos(s, it, st, f), ...size});
  const live = (it?: DsItem) => Boolean(it) && !(it!.at !== undefined && f < it!.at) && !(it!.out !== undefined && f >= it!.out);
  const byId = (id: string) => s.items.find((i) => i.id === id);
  let pairs: [DsItem, DsItem, boolean][] = [];
  if (s.kind === 'linkedlist') pairs = s.items.slice(1).map((b, i) => [s.items[i], b, true]);
  if (s.kind === 'tree') pairs = s.items.filter((i) => i.parent).map((i) => [byId(i.parent!)!, i, false]);
  if (s.kind === 'graph') pairs = (s.edges ?? []).map(([a, b]) => [byId(a)!, byId(b)!, false]);
  return (
    <svg style={{position: 'absolute', left: 0, top: 0, overflow: 'visible'}} width={1} height={1}>
      {pairs.map(([a, b, arrow], i) => {
        if (!live(a) || !live(b)) return null;
        // tree edges run bottom to top, which leaves a node's sides clear for a pointer
        const d = edgePath(box(a), box(b), s.kind === 'tree' ? ['bottom', 'top'] : undefined);
        const line = draw(f, Math.max(a.at ?? -100, b.at ?? -100) + 4, Math.max(a.at ?? -100, b.at ?? -100) + 18, pathLength(d));
        const both = [a, b].every((n) => ['visited', 'found', 'active'].includes(st.marks[n.id]?.mark ?? ''));
        const end = box(b);
        return (
          <g key={i}>
            <path d={d} fill="none" stroke={both ? C.accent : C.line} strokeWidth={both ? 7 : 4} strokeDasharray={line.strokeDasharray} strokeDashoffset={line.strokeDashoffset} />
            {arrow && line.progress > 0.9 && <path d="M -16 -10 L 2 0 L -16 10 Z" fill={both ? C.accent : C.line} transform={`translate(${end.x} ${end.y + end.h / 2})`} />}
          </g>
        );
      })}
    </svg>
  );
};

const Pointers: React.FC<{s: DsStructure; st: DsState; f: number}> = ({s, st, f}) => {
  const size = cellSize(s.kind);
  const mine = Object.entries(st.pointers).filter(([, p]) => p && p.structure === s.id) as [string, NonNullable<DsState['pointers'][string]>][];
  return (
    <>
      {mine.map(([name, p]) => {
        const to = slotPos(s, s.items[p.slot], p.slot);
        const from = p.from === null ? to : slotPos(s, s.items[p.from], p.from);
        const t = sp(f, p.at, {damping: 17, stiffness: 140});
        const x = from.x + (to.x - from.x) * t + size.w / 2;
        const y = from.y + (to.y - from.y) * t + size.h;
        // two pointers on one slot stack instead of overlapping
        const rank = mine.filter(([n, q]) => q.slot === p.slot && n < name).length;
        if (s.kind === 'tree' || s.kind === 'graph') {
          const w = Math.max(76, name.length * 20 + 48);
          const h = 52;
          // same spot rules for the old and the new node, so the name glides between two clear places
          const here = placePointer(s, p.slot, w, h).box;
          const was = p.from === null ? here : placePointer(s, p.from, w, h).box;
          return (
            <div key={name} style={{position: 'absolute', left: was.x + (here.x - was.x) * t, top: was.y + (here.y - was.y) * t - rank * (h + 8), width: w, height: h, display: 'flex', alignItems: 'center', justifyContent: 'center', opacity: p.from === null ? ease(f, p.at, p.at + 8) : 1}}>
              <Badge bg={C.accent2} text={C.onAccent} border={C.accent2} size={30}>{name}</Badge>
            </div>
          );
        }
        return (
          <div key={name} style={{position: 'absolute', left: x, top: y + (s.indices === false || s.kind !== 'array' ? 6 : 46), width: 0, height: 0}}>
            <div style={{position: 'absolute', transform: 'translateX(-50%)', display: 'flex', flexDirection: 'column', alignItems: 'center', ...(p.from === null ? {opacity: ease(f, p.at, p.at + 8)} : {})}}>
              <svg width={30} height={34 + rank * 62} viewBox={`0 0 30 ${34 + rank * 62}`}><path d={`M15 0 L28 20 H19 V ${34 + rank * 62} H11 V20 H2 Z`} fill={C.accent2} /></svg>
              <Badge bg={C.accent2} text={C.onAccent} border={C.accent2} size={32}>{name}</Badge>
            </div>
          </div>
        );
      })}
    </>
  );
};

/** the code pane is hidden in SPLIT, so a shot that includes it frames only the structures there */
const withoutCode = (shots: DataStructureCanvasProps['shots']) =>
  shots.map((s) => {
    if (s.split || !Array.isArray(s.focus) || !s.focus.includes('code')) return s;
    const rest = s.focus.filter((id) => id !== 'code');
    return rest.length ? {...s, split: {focus: rest}} : s;
  });

export const DataStructureCanvas: React.FC<DataStructureCanvasProps> = ({data, code, stepLabel = 'Step', hud, ...world}) => {
  const f = useCurrentFrame();
  const st = stateAtFrame(data, f);
  const boxes: Record<string, Box> = {};
  for (const s of data.structures) boxes[s.id] = structureBox(s, titleRise(data, s));
  if (code) boxes.code = {x: code.x, y: code.y, w: code.width ?? 972, h: codeHeight(Math.max(...code.code.map((c) => c.lines.length)), code.size ?? 30)};
  const main = data.structures[0];
  return (
    <WorldStage {...world} shots={withoutCode(world.shots)} frames={world.frames ?? FRAMES_9x16_TEXT} boxes={boxes} fitDefaults={{pad: 0, maxZoom: 1.4}} hud={hud ? () => hud : undefined}>
      {(view) => (
        <>
          {data.structures.map((s) => (
            <React.Fragment key={s.id}>
              {s.title && <div style={{position: 'absolute', left: s.x, top: s.y - titleRise(data, s), fontFamily: inter, fontWeight: 800, fontSize: 34, color: C.textDim, whiteSpace: 'nowrap'}}>{s.title}</div>}
              {s.kind === 'hashmap' && Array.from({length: s.buckets ?? 0}, (_, i) => (
                <div key={i} style={{position: 'absolute', left: s.x, top: s.y + i * 130, width: 104, height: 104, boxSizing: 'border-box', border: BORDER, borderRadius: R, background: C.paper, display: 'flex', alignItems: 'center', justifyContent: 'center', fontFamily: mono, fontWeight: 700, fontSize: 36, color: C.textDim}}>{i}</div>
              ))}
              <Links s={s} st={st} f={f} />
              {s.kind === 'array' && s.indices !== false && s.items.map((_, i) => (
                <div key={i} style={{position: 'absolute', left: s.x + i * CELL, top: s.y + CELL + 4, width: CELL, opacity: quiet(s, st, f), textAlign: 'center', fontFamily: mono, fontWeight: 500, fontSize: 34, color: C.textDim}}>{i}</div>
              ))}
              {s.items.map((it) => <Cell key={it.id} s={s} item={it} st={st} f={f} />)}
              <div style={{opacity: quiet(s, st, f)}}><Pointers s={s} st={st} f={f} /></div>
            </React.Fragment>
          ))}
          {main && stepLabel !== false && st.step > 0 && (
            <div style={{position: 'absolute', left: boxes[main.id].x + boxes[main.id].w, top: boxes[main.id].y + 4, transform: 'translateX(-100%)'}}>
              <div style={{transform: `scale(${bump(f, [...data.steps].reverse().find((x) => x.at <= f && x.count !== false)?.at ?? 0)})`}}>
                <Badge bg={C.surface} text={C.text} border={C.border} size={32}>{stepLabel} {st.step}</Badge>
              </div>
            </div>
          )}
          {main && st.note && (
            <div style={{position: 'absolute', left: boxes[main.id].x, width: boxes[main.id].w, top: boxes[main.id].y + boxes[main.id].h + 8, display: 'flex', justifyContent: 'center'}}>
              <div key={st.note.at} style={{...enter(f, st.note.at, 1e9, 14), padding: '12px 28px', borderRadius: R, border: BORDER, background: C.surface, boxShadow: SHADOW, fontFamily: mono, fontWeight: 700, fontSize: 42, color: C.text, whiteSpace: 'nowrap', fontVariantLigatures: 'none'}}>{st.note.text}</div>
            </div>
          )}
          {/* dense code never goes in a SPLIT card (brand.md): the pane leaves early in the morph and returns late */}
          {code && <div style={{position: 'absolute', left: code.x, top: code.y, opacity: Math.max(0, 1 - view.split * 3)}}><CodePane {...code} /></div>}
        </>
      )}
    </WorldStage>
  );
};
