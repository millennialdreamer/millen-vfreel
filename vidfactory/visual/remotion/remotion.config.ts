import { Config } from "@remotion/cli/config";

// 画面无透明通道，JPEG 抽帧比 PNG 快很多
Config.setVideoImageFormat("jpeg");
Config.setOverwriteOutput(true);
// 输出目录给 provider 管，这里不设 outName
