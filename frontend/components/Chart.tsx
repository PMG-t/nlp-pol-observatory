"use client";

import { BarChart, HeatmapChart, LineChart, PieChart, ScatterChart, GraphChart, SankeyChart, TreemapChart } from "echarts/charts";
import { BrushComponent, ToolboxComponent, DataZoomComponent, GridComponent, LegendComponent, LegendScrollComponent, TooltipComponent, VisualMapComponent } from "echarts/components";
import * as echarts from "echarts/core";
import { CanvasRenderer } from "echarts/renderers";
import { useEffect, useRef } from "react";

import { usePreferences } from "@/app/providers";

echarts.use([BarChart, LineChart, HeatmapChart, PieChart, ScatterChart, GraphChart, SankeyChart, TreemapChart, BrushComponent, ToolboxComponent, GridComponent, TooltipComponent, LegendComponent, LegendScrollComponent, VisualMapComponent, DataZoomComponent, CanvasRenderer]);

export type ChartColors = { fg: string; muted: string; line: string; surface: string; accent: string; width: number };
export type ChartOption = echarts.EChartsCoreOption;

function readColors(element: HTMLElement): ChartColors {
  const style = getComputedStyle(document.documentElement);
  const get = (name: string) => style.getPropertyValue(name).trim();
  return { fg: get("--foreground"), muted: get("--muted"), line: get("--border"), surface: get("--surface"), accent: get("--accent"), width: element.clientWidth };
}

export type ChartPointEvent = { name: string; dataIndex: number; seriesIndex: number; value: unknown; dataType?: string; data?: unknown };

type Props = {
  build: (colors: ChartColors) => ChartOption;
  height: number;
  label: string;
  onSelect?: (event: ChartPointEvent) => void;
  onBrush?: (indices: number[]) => void;
  onBrushRange?: (range: number[]) => void;
  brushActive?: boolean;
};

export default function Chart({ build, height, label, onSelect, onBrush, onBrushRange, brushActive }: Props) {
  const element = useRef<HTMLDivElement>(null);
  const instance = useRef<echarts.ECharts | null>(null);
  const select = useRef(onSelect);
  const brush = useRef(onBrush);
  const brushRange = useRef(onBrushRange);
  useEffect(() => { brushRange.current = onBrushRange; }, [onBrushRange]);
  useEffect(() => { brush.current = onBrush; }, [onBrush]);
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
      if (event.componentType === "series" && Number.isInteger(event.dataIndex) ) {
        select.current?.(event as ChartPointEvent);
      }
    });
    chart.on("brushSelected", (event: unknown) => {
      const batch = (event as { batch?: { areas?: unknown[]; selected?: { seriesIndex: number; dataIndex: number[] }[] }[] }).batch?.[0];
      if (batch?.areas?.length) {
        const indices = batch.selected?.find(item => item.seriesIndex === 0)?.dataIndex ?? [];
        if (indices.length) brush.current?.(indices);
      }
    });
    chart.on("brushEnd", (event: unknown) => {
      const area = (event as {areas?: {coordRange?: number[][]}[]}).areas?.[0];
      const range = area?.coordRange;
      if (range?.length === 2 && range.every(pair => pair.length === 2 && pair.every(Number.isFinite))) {
        brushRange.current?.([Math.min(...range[0]), Math.max(...range[0]), Math.min(...range[1]), Math.max(...range[1])]);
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

  useEffect(() => {
    if (brushActive !== undefined) instance.current?.dispatchAction({
      type: "takeGlobalCursor", key: "brush", brushOption: { brushType: brushActive ? "rect" : false, brushMode: "single" },
    });
  }, [brushActive, build, theme]);

  return <div ref={element} role="img" aria-label={label} style={{ height, width: "100%", cursor: onSelect ? "pointer" : "default" }} />;
}
