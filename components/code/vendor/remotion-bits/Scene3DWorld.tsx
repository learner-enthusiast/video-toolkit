// Toolkit wrapper over the vendored Scene3D: camera stops on cue frames. Spec: components/specs/Scene3DWorld.md.
import React from 'react';
import {useVideoConfig} from 'remotion';
import {Scene3D} from './Scene3D/Scene3D';
import {Step} from './Scene3D/Step';

export type Scene3DStop = {
  id: string;
  /** cue frame where the camera starts flying to this stop; ignored on the first (the opening view) */
  at: number;
  x?: number;
  y?: number;
  z?: number;
  rotateX?: number;
  rotateY?: number;
  rotateZ?: number;
  scale?: number;
  /** what stands at this stop, centred on it */
  content?: React.ReactNode;
};

export type Scene3DWorldProps = {
  stops: Scene3DStop[];
  /** length of every camera flight in frames, ease-in-out */
  moveFrames?: number;
  perspective?: number;
  /** scenery that belongs to the world, not to one stop (wrap each piece in Element3D) */
  children?: React.ReactNode;
};

/** One persistent 3D world; the camera flies from stop to stop on the stops' cue frames. */
export const Scene3DWorld: React.FC<Scene3DWorldProps> = ({stops, moveFrames = 24, perspective = 1200, children}) => {
  const {durationInFrames} = useVideoConfig();
  return (
    <Scene3D perspective={perspective} transitionDuration={moveFrames} easing="easeInOutCubic">
      {stops.map(({id, at, content, ...pose}, i) => {
        const start = i === 0 ? 0 : at;
        const end = i + 1 < stops.length ? stops[i + 1].at : Math.max(durationInFrames, start + 1);
        return (
          <Step key={id} id={id} duration={Math.max(1, end - start)} {...pose}>
            {content}
          </Step>
        );
      })}
      {children}
    </Scene3D>
  );
};
