// Spec: components/specs/CodeMorph.md. Code as a world: one editor card that morphs between versions, with an
// optional terminal pane (TerminalCard) the camera can move to. Needs scaffold --code (codehike).
import React from 'react';
import {useCurrentFrame} from 'remotion';
import {ease} from '../../anim';
import {WorldStage, type WorldProps} from '../_base/WorldStage';
import {FRAMES_9x16_TEXT, type Box} from '../_base/framing';
import {TerminalCard} from '../../TerminalCard/TerminalCard';
import {CodePane, codeHeight, linesBox, versionAt, type CodePaneProps} from './CodePane';

export type {HighlightedVersion} from './codeLayout';
export type {VersionKey, FocusKey, CodeNote, LineKey, CodePaneProps} from './CodePane';
export {CodePane} from './CodePane';

export type CodeMorphData = CodePaneProps & {
  /** a terminal under the code, reusing TerminalCard */
  terminal?: Omit<React.ComponentProps<typeof TerminalCard>, 'w'>;
};

export type CodeMorphProps = WorldProps & {data: CodeMorphData; hud?: React.ReactNode};

const TERMINAL_H = 560;
const GAP = 70;

export const CodeMorph: React.FC<CodeMorphProps> = ({data, hud, ...world}) => {
  const f = useCurrentFrame();
  const {terminal, ...pane} = data;
  const width = pane.width ?? 972;
  const size = pane.size ?? 30;
  const {now, prev, p, at, dur} = versionAt(f, pane.code, pane.versions);
  // the focus box grows with the morph: a box that jumped would make the camera jump
  const grown = p < 1 ? ease(f, at, at + dur * 0.7) : 1;
  const shownLines = prev.lines.length + (now.lines.length - prev.lines.length) * grown;
  const most = Math.max(...pane.code.map((c) => c.lines.length));
  // the card stays put while it grows, so the camera's targets don't drift with the version
  const tallest = codeHeight(most, size, 1);
  const boxes: Record<string, Box> = {code: {x: 0, y: 0, w: width, h: codeHeight(shownLines, size, 1)}};
  // `ref:<name>` focuses an annotated line range, in whichever version has it
  for (const v of pane.code) {
    for (const [name, range] of Object.entries(v.refs)) {
      if (v.id === now.id || !boxes[`ref:${name}`]) boxes[`ref:${name}`] = linesBox(range, width, size);
    }
  }
  if (terminal) boxes.terminal = {x: 0, y: tallest + GAP, w: width, h: TERMINAL_H};
  const bounds: Box = {x: 0, y: 0, w: width, h: terminal ? tallest + GAP + TERMINAL_H : codeHeight(shownLines, size, 1)};
  return (
    // code must stay readable: the card fills the width, and the camera pans rather than shrinking it
    <WorldStage {...world} frames={world.frames ?? FRAMES_9x16_TEXT} boxes={boxes} bounds={bounds} fitDefaults={{pad: 0, maxZoom: 1.2, minZoom: 28 / size}} hud={hud ? () => hud : undefined}>
      {() => (
        <>
          <div style={{position: 'absolute', left: 0, top: 0}}><CodePane {...pane} width={width} size={size} /></div>
          {terminal && <div style={{position: 'absolute', left: 0, top: tallest + GAP}}><TerminalCard {...terminal} w={width} /></div>}
        </>
      )}
    </WorldStage>
  );
};
