import React from "react";
import type { SceneComponent } from "../types";
import { KineticText } from "./KineticText";
import { Tags } from "./Tag";

/** 没写专门画面的句子的兜底：屏幕大字 + 关键词标签。能跑，但不该出现在正式成片里 */
export const AutoScene: SceneComponent = ({ line, theme }) => (
  <>
    <KineticText text={line.onScreen} theme={theme} size={line.onScreen.length > 10 ? 80 : 104} />
    {line.brollKeywords.length ? <Tags items={line.brollKeywords.slice(0, 4)} theme={theme} delay={12} /> : null}
  </>
);
