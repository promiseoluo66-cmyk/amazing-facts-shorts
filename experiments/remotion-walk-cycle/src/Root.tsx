import React from 'react';
import {Composition} from 'remotion';
import {FactShockWalkCycle} from './WalkCycle';

export const RemotionRoot: React.FC = () => (
  <Composition id="FactShockWalkCycle" component={FactShockWalkCycle}
    durationInFrames={240} fps={30} width={1080} height={1920} />
);
