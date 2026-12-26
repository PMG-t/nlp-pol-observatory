"use client";

import { BarChart, HeatmapChart, LineChart, PieChart } from "echarts/charts";
import { DataZoomComponent, GridComponent, LegendComponent, LegendScrollComponent, TooltipComponent, VisualMapComponent } from "echarts/components";
import * as echarts from "echarts/core";
import { CanvasRenderer } from "echarts/renderers";
import { useEffect, useRef } from "react";

import { usePreferences } from "@/app/providers";

echarts.use([BarChart, LineChart, HeatmapChart, PieChart, GridComponent, TooltipComponent, LegendComponent, LegendScrollComponent, VisualMapComponent, DataZoomComponent, CanvasRenderer]);

export type ChartColors = { fg: string; muted: string; line: string; surface: string; accent: string; width: number };
export type ChartOption = echarts.EChartsCoreOption;

function readColors(element: HTMLElement): ChartColors {
  const style = getComputedStyle(document.documentElement);
  const get = (name: string) => style.getPropertyValue(name).trim();
  return { fg: get("--foreground"), muted: get("--muted"), line: get("--border"), surface: get("--surface"), accent: get("--accent"), width: element.clientWidth };
}

export type ChartPointEvent = { name: string; dataIndex: number; seriesIndex: number; value: unknown };

type Props = {
  build: (colors: ChartColors) => ChartOption;
  height: number;
  label: string;
  onSelect?: (event: ChartPointEvent) => void;
};

export default function Chart({ build, height, label, onSelect }: Props) {
  const element = useRef<HTMLDivElement>(null);
  const instance = useRef<echarts.ECharts | null>(null);
  const select = useRef(onSelect);
  const latestBuild = useRef(build);
  useEffect(() => { latestBuild.current = build; }, [build]);
  const { theme } = usePreferences();

  useEffect(() => {
    select.current = onSelect;
  }, [onSelect]);

  useEffect(() => {
    const chart = echarts.init(element.current!);
    instance.current = chart;
    chart.on("click", (event) => {
      if (event.componentType === "series" && Number.isInteger(event.dataIndex) && event.value != null) {
        select.current?.(event as ChartPointEvent);
      }
    });
    let width = element.current!.clientWidth;
    const observer = new ResizeObserver(() => {
      chart.resize();
      const target = element.current;
      if (target && target.clientWidth !== width) {
        width = target.clientWidth;
        const colors = readColors(target);
        chart.setOption({ textStyle: { fontFamily: "Inter Variable, system-ui, sans-serif", color: colors.fg }, animationDuration: 150, ...latestBuild.current(colors) }, true);
      }
    });
    observer.observe(element.current!);
    return () => {
      observer.disconnect();
      chart.dispose();
      instance.current = null;
    };
  }, []);

  useEffect(() => {
    const colors = readColors(element.current!);
    instance.current?.setOption(
      {
        textStyle: { fontFamily: "Inter Variable, system-ui, sans-serif", color: colors.fg },
        animationDuration: 150,
        ...build(colors),
      },
      true,
    );
  }, [build, theme]);

  return <div ref={element} role="img" aria-label={label} style={{ height, width: "100%", cursor: onSelect ? "pointer" : "default" }} />;
}
