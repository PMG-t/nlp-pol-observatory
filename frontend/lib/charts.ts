/* ECharts option builders. They only render numbers computed by the server. */
import type { ChartColors, ChartOption } from "@/components/Chart";
import { fmt } from "./format";

const tooltipStyle = (c: ChartColors) => ({ backgroundColor: c.surface, borderColor: c.line, textStyle: { color: c.fg } });
const valueAxis = (c: ChartColors, formatter?: (v: number) => string) => ({
  type: "value" as const,
  splitLine: { lineStyle: { color: c.line } },
  axisLabel: { color: c.muted, formatter },
});
const categoryAxis = (c: ChartColors, data: string[]) => ({
  type: "category" as const,
  data,
  axisLine: { lineStyle: { color: c.line } },
  axisLabel: { color: c.muted },
  axisTick: { show: false },
});

export function timeline(months: string[], values: number[], zoom = true) {
  return columns(months.map(fmt.month), values, (v) => `${fmt.int(v)} post`, fmt.int, zoom);
}

export function columns(
  categories: string[],
  values: (number | null)[],
  tooltip: (v: number) => string,
  axis: (v: number) => string,
  zoom = false,
) {
  return (c: ChartColors): ChartOption => ({
    grid: { left: 48, right: 12, top: 12, bottom: zoom ? 56 : 28 },
    tooltip: { trigger: "axis", ...tooltipStyle(c), valueFormatter: (v: unknown) => (v == null ? "n.d." : tooltip(v as number)) },
    xAxis: categoryAxis(c, categories),
    yAxis: valueAxis(c, axis),
    dataZoom: zoom ? [{ type: "slider", height: 18, bottom: 6, borderColor: c.line, textStyle: { color: c.muted } }] : undefined,
    series: [{ type: "bar", data: values, itemStyle: { color: c.accent }, barCategoryGap: "20%" }],
  });
}

export function horizontalBars(
  categories: string[],
  values: number[],
  format: (v: number) => string,
  color?: (name: string) => string,
  labelWidth = 170,
) {
  return (c: ChartColors): ChartOption => ({
    grid: { left: labelWidth, right: 64, top: 4, bottom: 4 },
    tooltip: { trigger: "item", ...tooltipStyle(c), valueFormatter: (v: unknown) => format(v as number) },
    xAxis: { ...valueAxis(c), axisLabel: { show: false }, splitLine: { show: false } },
    yAxis: { ...categoryAxis(c, categories), inverse: true, axisLine: { show: false }, axisLabel: { color: c.fg, width: labelWidth - 10, overflow: "truncate" } },
    series: [
      {
        type: "bar",
        data: values.map((value, i) => ({ value, itemStyle: { color: color?.(categories[i]) ?? c.accent } })),
        label: { show: true, position: "right", color: c.muted, formatter: (p: { value: number }) => format(p.value) },
        barCategoryGap: "30%",
      },
    ],
  });
}

export function pairedBars(categories: string[], series: { name: string; values: (number | null)[]; color?: string }[]) {
  return (c: ChartColors): ChartOption => ({
    grid: { left: 190, right: 16, top: 28, bottom: 24 },
    legend: { top: 0, textStyle: { color: c.fg } },
    tooltip: { trigger: "axis", ...tooltipStyle(c), valueFormatter: (v: unknown) => fmt.pct(v as number) },
    xAxis: valueAxis(c, (v) => fmt.pct(v)),
    yAxis: { ...categoryAxis(c, categories), inverse: true, axisLabel: { color: c.fg, width: 180, overflow: "truncate" } },
    series: series.map((s, i) => ({ type: "bar", name: s.name, data: s.values, itemStyle: { color: s.color ?? (i ? c.line : c.accent) } })),
  });
}

export function heatmap(
  rows: string[],
  columns: string[],
  cells: [number, number, number][],
  format: (v: number) => string = fmt.pct,
) {
  const max = Math.max(0.01, ...cells.map(([, , v]) => v));
  return (c: ChartColors): ChartOption => ({
    grid: { left: 230, right: 8, top: 56, bottom: 44 },
    tooltip: {
      ...tooltipStyle(c),
      formatter: (p: { value: [number, number, number] }) => `${rows[p.value[1]]}<br>${columns[p.value[0]]}: <b>${format(p.value[2])}</b>`,
    },
    xAxis: { ...categoryAxis(c, columns), position: "top", axisLine: { show: false }, axisLabel: { color: c.fg, interval: 0, width: 90, overflow: "break" } },
    yAxis: { ...categoryAxis(c, rows), inverse: true, axisLine: { show: false }, axisLabel: { color: c.fg, width: 220, overflow: "truncate" } },
    visualMap: {
      min: 0, max, orient: "horizontal", left: "center", bottom: 0, calculable: false, text: [format(max), format(0)],
      inRange: { color: [c.surface, c.accent] }, textStyle: { color: c.muted },
    },
    series: [
      {
        type: "heatmap",
        data: cells.map((value) => ({ value, label: { color: value[2] > max * 0.55 ? c.surface : c.fg } })),
        itemStyle: { borderColor: c.line, borderWidth: 1 },
        label: { show: true, formatter: (p: { value: [number, number, number] }) => format(p.value[2]) },
      },
    ],
  });
}

export function multiLine(
  categories: string[],
  series: { name: string; color: string; values: (number | null)[] }[],
  format: (v: number) => string,
) {
  return (c: ChartColors): ChartOption => ({
    grid: { left: 52, right: 12, top: 56, bottom: 56 },
    legend: { top: 0, type: "scroll", textStyle: { color: c.fg }, pageTextStyle: { color: c.muted } },
    tooltip: { trigger: "axis", ...tooltipStyle(c), valueFormatter: (v: unknown) => (v == null ? "n.d." : format(v as number)) },
    xAxis: categoryAxis(c, categories),
    yAxis: valueAxis(c, format),
    dataZoom: [{ type: "slider", height: 18, bottom: 6, borderColor: c.line, textStyle: { color: c.muted } }],
    series: series.map((s, i) => ({
      type: "line", name: s.name, data: s.values, connectNulls: false, symbol: ["circle", "rect", "triangle", "diamond", "pin"][i % 5],
      symbolSize: 6, itemStyle: { color: s.color }, lineStyle: { color: s.color, width: 2 },
    })),
  });
}
