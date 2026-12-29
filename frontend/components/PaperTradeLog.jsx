"use client";

import { ArrowLeftRight } from "lucide-react";
import { fmtCurrency } from "@/lib/format";

export default function PaperTradeLog({ trades }) {
  return (
    <div className="panel p3 paper-detail">
      <div className="panel-head">
        <div className="panel-title">Trade log</div>
        <div className="tag">{trades?.length || 0} trades</div>
      </div>
      {trades && trades.length > 0 ? (
        <div className="paper-table-wrap">
          <table className="cmp-table paper-trade-table">
            <thead>
              <tr>
                <th>Date</th>
                <th>Side</th>
                <th>Quantity</th>
                <th>Price</th>
                <th>Cash after</th>
              </tr>
            </thead>
            <tbody>
              {trades
                .slice()
                .reverse()
                .map((t, i) => (
                  <tr key={i}>
                    <td>{t.date}</td>
                    <td>
                      <span className={`paper-side ${t.side === "buy" ? "buy" : "sell"}`}>
                        {t.side.toUpperCase()}
                      </span>
                    </td>
                    <td>{t.quantity.toFixed(0)}</td>
                    <td>{fmtCurrency(t.price, 2)}</td>
                    <td>{fmtCurrency(t.cash_after, 2)}</td>
                  </tr>
                ))}
            </tbody>
          </table>
        </div>
      ) : (
        <div className="paper-empty">
          <div className="paper-empty-icon"><ArrowLeftRight size={20} strokeWidth={1.75} /></div>
          <div className="paper-empty-title">No trades yet</div>
          Step the portfolio forward to begin.
        </div>
      )}
    </div>
  );
}
