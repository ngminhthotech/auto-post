import React from "react";
import { AbsoluteFill, useCurrentFrame } from "remotion";
import { C, FONT } from "../brand";
import type { Cell } from "../types";
import { industryOf } from "../derive";
import { BrandBackground, ease, TopBar, useSpring } from "../ui";
import { CoLogo, Ico, Title } from "./kit";

const ONE_LINE: React.CSSProperties = { whiteSpace: "nowrap", overflow: "hidden", textOverflow: "ellipsis" };

const CellCard: React.FC<{ cell: Cell; i: number; compact?: boolean }> = ({ cell, i, compact }) => {
  const frame = useCurrentFrame();
  const d = 20 + i * 8;
  const s = useSpring(d, 12, 160);
  return (
    <div style={{ background: "#fff", color: C.ink, borderRadius: 26, padding: compact ? "16px 20px" : "24px 24px", borderTop: `10px solid ${cell.color}`, boxShadow: "0 16px 40px rgba(3,10,60,.3)", scale: String(s), opacity: ease(frame, d, d + 6, [0, 1]) }}>
      <div style={{ display: "flex", alignItems: "center", gap: 8, color: cell.color, fontSize: compact ? 34 : 40, fontWeight: 900 }}>
        <Ico name="pin" size={compact ? 34 : 40} color={cell.color} />
        {cell.province}
      </div>
      {cell.jobs.slice(0, 2).map((j, k) => {
        const ind = industryOf(j);
        return (
          <div key={k} style={{ marginTop: compact ? 10 : 18, paddingTop: k ? (compact ? 10 : 18) : 0, borderTop: k ? "2px solid #E6E9F2" : "none" }}>
            <div style={{ display: "flex", alignItems: "center", gap: 12 }}>
              <CoLogo src={j.logo} size={compact ? 40 : 56} icon={ind.icon} color={ind.color} />
              <div style={{ fontSize: compact ? 25 : 30, fontWeight: 800, lineHeight: 1.15, minWidth: 0 }}>{j.pos}</div>
            </div>
            <div style={{ fontSize: compact ? 20 : 24, color: C.muted, marginTop: compact ? 2 : 6, ...(compact ? ONE_LINE : {}) }}>{j.co}</div>
            <div style={{ fontSize: compact ? 25 : 30, color: C.orange, fontWeight: 900, marginTop: compact ? 0 : 4 }}>{j.sal}</div>
          </div>
        );
      })}
    </div>
  );
};

// Miền Tây: mỗi tỉnh một thẻ, liệt kê việc nổi bật (không dùng bản đồ để tránh sai lệch địa giới).
// Tối đa 6 tỉnh, mỗi tỉnh 2 việc; từ 5 tỉnh trở lên thẻ gọn hơn để vừa khung.
export const WestScene: React.FC<{ grid: { name: string; sub: string; cells: Cell[] } }> = ({ grid }) => {
  const cells = grid.cells.slice(0, 6);
  const compact = cells.length > 4;
  return (
  <AbsoluteFill style={{ fontFamily: FONT, color: "#fff" }}>
    <BrandBackground />
    <TopBar />
    <Title kicker="Miền Tây" title={grid.name} color="#2E8B3E" />
    <div style={{ position: "absolute", top: 480, left: 60, right: 60, display: "grid", gridTemplateColumns: "minmax(0, 1fr) minmax(0, 1fr)", gap: compact ? 18 : 24 }}>
      {cells.map((c, i) => (
        <CellCard key={i} cell={c} i={i} compact={compact} />
      ))}
    </div>
  </AbsoluteFill>
  );
};
