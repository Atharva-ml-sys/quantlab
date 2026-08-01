"use client";

import { fmtCurrency } from "@/lib/format";

export default function PaperTradeLog({ trades }) {
  return (
    <div className="panel">
      <div className="panel-head">
        <div className="panel-title">Trade log</div>
        <div className="tag">{trades?.length || 0} trades</div>
      </div>
      {trades && trades.length > 0 ? (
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
                  <td className={t.side === "buy" ? "paper-side-buy" : "paper-side-sell"}>
                    {t.side.toUpperCase()}
                  </td>
                  <td>{t.quantity.toFixed(0)}</td>
                  <td>{fmtCurrency(t.price, 2)}</td>
                  <td>{fmtCurrency(t.cash_after, 2)}</td>
                </tr>
              ))}
          </tbody>
        </table>
      ) : (
        <div className="text-text-dim text-[12px] py-6 px-[18px] text-center">
          No trades yet — step the portfolio forward to begin.
        </div>
      )}
    </div>
  );
}
