/* Adapts the server ChartSpec to ECharts and reads an AnalysisSpec from the URL. It never computes measures. */
import { apiFilters } from "./analyses";
import { columns, heatmap, horizontalBars, multiLine } from "./charts";
import type { Schemas } from "./client";
import { readFilters } from "./filters";
import { fmt } from "./format";
import { partyColor, type Theme } from "./palette";

export type Spec = Schemas["AnalysisSpec"];
type Result = Schemas["AnalysisResult"];
type Dimension = Spec["group_by"];
export type Selected = Schemas["Selection"][];

export const DIMENSIONS: Record<Dimension, string> = {
  month: "Mese", year: "Anno", party: "Partito", profile: "Profilo", topic: "Tema (legacy)",
};
const SERIES_COLORS = ["#b52031", "#285b94", "#246c4d", "#875500", "#7b3fa3", "#0f7383"];

export function readSpec(search: { get(k: string): string | null; getAll(k: string): string[] }): Spec {
  const run = search.get("run");
  const metric = search.get("metric");
  return {
    metric: run ? "label_share" : metric === "comments" || metric === "match_share" ? metric : "posts",
    group_by: (search.get("group") as Dimension | null) ?? "party",
    split_by: (search.get("split") as Dimension | null) ?? null,
    filters: apiFilters(readFilters(search)),
    run_id: run,
  };
}

const formatter = (result: Result) => (result.chart.y.format === "percent" ? fmt.pct : fmt.int);

export function categoryLabel(dimension: Dimension, category: Schemas["Category"]): string {
  return dimension === "month" ? fmt.month(category.key) : category.label;
}

export function pointName(result: Result, x: string, series: string | null): Selected {
  const selection: Selected = [{ dimension: result.chart.x.dimension, key: x }];
  if (series != null && result.chart.series) selection.push({ dimension: result.chart.series.dimension, key: series });
  return selection;
}

export function selectionLabel(result: Result, selection: Selected): string {
  return selection
    .map(({ dimension, key }) => {
      const axis = result.chart.x.dimension === dimension ? result.chart.x : result.chart.series;
      const found = axis?.values.find((value) => value.key === key);
      return found ? categoryLabel(dimension, found) : key;
    })
    .join(" · ");
}

export type Drawing = {
  height: number;
  minWidth?: number;
  build: ReturnType<typeof columns>;
  point: (event: { dataIndex: number; seriesIndex: number; value: unknown }) => Selected | null;
};

export function draw(result: Result, theme: Theme): Drawing {
  const { chart, cells } = result;
  const format = formatter(result);
  const share = chart.y.format === "percent";
  const byKey = new Map(cells.map((cell) => [`${cell.x}\u0000${cell.series ?? ""}`, cell]));
  const value = (x: string, series: string | null) => byKey.get(`${x}\u0000${series ?? ""}`)?.value ?? null;
  const x = chart.x.values;
  const series = chart.series?.values ?? [];
  // Shares always show how many posts they rest on; * marks fewer than 30.
  const labelled = (dimension: Dimension, category: Schemas["Category"], small: boolean) =>
    share ? `${categoryLabel(dimension, category)}${small ? " *" : ""} (n=${fmt.int(category.posts)})` : categoryLabel(dimension, category);
  const small = (key: string) => cells.some((cell) => cell.x === key && cell.small);
  const color = (dimension: Dimension, key: string, index: number) =>
    dimension === "party" ? partyColor(key, theme) : SERIES_COLORS[index % SERIES_COLORS.length];

  if (chart.kind === "heatmap") {
    const rows = x.map((category) => labelled(chart.x.dimension, category, small(category.key)));
    const data: [number, number, number][] = [];
    x.forEach((row, r) => series.forEach((column, c) => {
      const found = value(row.key, column.key);
      if (found != null) data.push([c, r, found]);
    }));
    return {
      height: 130 + x.length * 32,
      minWidth: 240 + series.length * 80,
      build: heatmap(rows, series.map((s) => categoryLabel(chart.series!.dimension, s)), data, format),
      point: (event) => {
        const [column, row] = event.value as [number, number];
        return pointName(result, x[row].key, series[column].key);
      },
    };
  }
  if (chart.kind === "line") {
    return {
      height: 320,
      build: multiLine(
        x.map((category) => categoryLabel(chart.x.dimension, category)),
        series.map((s, i) => ({
          name: s.label,
          color: color(chart.series!.dimension, s.key, i),
          values: x.map((category) => value(category.key, s.key)),
        })),
        format,
      ),
      point: (event) => pointName(result, x[event.dataIndex].key, series[event.seriesIndex].key),
    };
  }
  const point: Drawing["point"] = (event) => pointName(result, x[event.dataIndex].key, null);
  const values = x.map((category) => value(category.key, null));
  if (chart.x.dimension === "month" || chart.x.dimension === "year") {
    const labels = x.map((category) => categoryLabel(chart.x.dimension, category));
    return { height: 260, build: columns(labels, values, format, format, x.length > 24), point };
  }
  const labels = x.map((category) => labelled(chart.x.dimension, category, small(category.key)));
  const byLabel = new Map(labels.map((label, i) => [label, x[i].key]));
  const colorFor = chart.x.dimension === "party" ? (label: string) => partyColor(byLabel.get(label)!, theme) : undefined;
  return {
    height: Math.max(180, x.length * 28),
    build: horizontalBars(labels, values.map((v) => v ?? 0), format, colorFor, 230),
    point,
  };
}

/** The numbers behind the chart, one row per point that has data. */
export function tableRows(result: Result) {
  const share = result.chart.y.format === "percent";
  const { x, series } = result.chart;
  const headers = [x.title, ...(series ? [series.title] : []), ...(share ? ["Quota", "Sì", "Post classificati"] : [result.chart.y.title])];
  const rows = result.cells
    .filter((cell) => cell.value != null)
    .map((cell) => {
      const selection = pointName(result, cell.x, cell.series ?? null);
      return {
        selection,
        cells: [
          categoryLabel(x.dimension, x.values.find((v) => v.key === cell.x)!),
          ...(series ? [categoryLabel(series.dimension, series.values.find((v) => v.key === cell.series)!)] : []),
          ...(share ? [`${fmt.pct(cell.value)}${cell.small ? " *" : ""}`, cell.count, cell.total!] : [cell.count]),
        ],
      };
    });
  return { headers, rows };
}
