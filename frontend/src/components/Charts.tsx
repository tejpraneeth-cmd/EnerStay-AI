import type { EChartsCoreOption } from "echarts/core";
import { EChartBox } from "./EChartBox";

export function SavingsGaugeChart({ percentage }: { percentage: number }) {
  const clamped = Math.max(0, Math.min(100, percentage));
  const option: EChartsCoreOption = {
    series: [
      {
        type: "gauge",
        startAngle: 90,
        endAngle: -270,
        radius: "88%",
        pointer: { show: false },
        progress: {
          show: true,
          overlap: false,
          roundCap: true,
          clip: false,
          itemStyle: { color: "#F2AC19" },
        },
        axisLine: {
          lineStyle: {
            width: 14,
            color: [[1, "#EEECE5"]],
          },
        },
        splitLine: { show: false },
        axisTick: { show: false },
        axisLabel: { show: false },
        data: [{ value: Number(clamped.toFixed(1)) }],
        detail: {
          valueAnimation: true,
          fontSize: 24,
          fontWeight: 700,
          color: "#262626",
          offsetCenter: [0, 0],
          formatter: "{value}%",
        },
      },
    ],
  };
  return <EChartBox option={option} height={150} />;
}

export function EnergyFlowChart({
  series,
}: {
  series: Array<{ timestamp: string; power_kw: number; energy_kwh: number }>;
}) {
  const times = series.map((s) => s.timestamp.slice(11, 16));
  const powers = series.map((s) => s.power_kw);

  const option: EChartsCoreOption = {
    grid: { left: 42, right: 16, top: 18, bottom: 26 },
    tooltip: {
      trigger: "axis",
      backgroundColor: "#FFFFFF",
      borderColor: "#E5E2D9",
      textStyle: { color: "#262626", fontSize: 12 },
    },
    xAxis: {
      type: "category",
      data: times,
      boundaryGap: false,
      axisLine: { lineStyle: { color: "#E5E2D9" } },
      axisLabel: { color: "#737373", fontSize: 11 },
    },
    yAxis: {
      type: "value",
      name: "kW",
      nameTextStyle: { color: "#737373", fontSize: 11 },
      splitLine: { lineStyle: { color: "#EEECE5", type: "dashed" } },
      axisLabel: { color: "#737373", fontSize: 11 },
    },
    series: [
      {
        name: "Hotel Power (kW)",
        type: "line",
        smooth: true,
        showSymbol: false,
        data: powers,
        lineStyle: { width: 2.5, color: "#F2AC19" },
        itemStyle: { color: "#F2AC19" },
        areaStyle: {
          color: {
            type: "linear",
            x: 0,
            y: 0,
            x2: 0,
            y2: 1,
            colorStops: [
              { offset: 0, color: "rgba(242, 172, 25, 0.35)" },
              { offset: 1, color: "rgba(242, 172, 25, 0.02)" },
            ],
          },
        },
      },
    ],
  };
  return <EChartBox option={option} height={195} />;
}

export function DeviceUsageBarChart({
  breakdown,
}: {
  breakdown: Array<{ category: string; energy_kwh: number }>;
}) {
  const categories = breakdown.map((b) => b.category);
  const values = breakdown.map((b) => Number(b.energy_kwh.toFixed(4)));

  const option: EChartsCoreOption = {
    grid: { left: 72, right: 24, top: 10, bottom: 22 },
    tooltip: {
      trigger: "axis",
      axisPointer: { type: "shadow" },
      backgroundColor: "#FFFFFF",
      borderColor: "#E5E2D9",
      textStyle: { color: "#262626", fontSize: 12 },
    },
    xAxis: {
      type: "value",
      splitLine: { lineStyle: { color: "#EEECE5", type: "dashed" } },
      axisLabel: { color: "#737373", fontSize: 10 },
    },
    yAxis: {
      type: "category",
      data: categories,
      axisLine: { show: false },
      axisTick: { show: false },
      axisLabel: { color: "#262626", fontWeight: 600, fontSize: 11 },
    },
    series: [
      {
        name: "Energy (kWh)",
        type: "bar",
        barWidth: 16,
        data: values,
        itemStyle: {
          color: "#F2AC19",
          borderRadius: [0, 8, 8, 0],
        },
      },
    ],
  };
  return <EChartBox option={option} height={155} />;
}
