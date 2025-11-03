// pages/retailer_platform.tsx
import React, { useMemo, useState } from "react";

// Local emoji icon map
const Icon = ({ name }: { name: string }) => {
  const icons: Record<string, string> = {
    menu: "📋",
    store: "🏬",
    truck: "🚚",
    chart: "📊",
    package: "📦",
    settings: "⚙️",
    alert: "⚠️",
    check: "✅",
  };
  return <span>{icons[name] || "⬜"}</span>;
};

// Simple UI primitives
const Card = ({ title, children }: { title: string; children: React.ReactNode }) => (
  <div className="bg-white shadow-md rounded-lg p-4 mb-4">
    <h3 className="font-semibold mb-2 text-gray-800">{title}</h3>
    {children}
  </div>
);

const TinyBarChart = () => {
  const data = [3, 5, 4, 6, 7, 3];
  return (
    <svg width="100%" height="40">
      {data.map((v, i) => (
        <rect key={i} x={i * 20} y={40 - v * 5} width="10" height={v * 5} fill="#3b82f6" />
      ))}
    </svg>
  );
};

const TinyLineChart = () => {
  const data = [3, 5, 4, 6, 7, 3];
  const points = data.map((v, i) => `${i * 20},${40 - v * 5}`).join(" ");
  return (
    <svg width="100%" height="40">
      <polyline fill="none" stroke="#10b981" strokeWidth="2" points={points} />
    </svg>
  );
};

export default function RetailerPlatform() {
  const [alerts, setAlerts] = useState([
    { id: 1, message: "Low stock: T-shirt", type: "alert" },
    { id: 2, message: "Shipment delayed", type: "alert" },
    { id: 3, message: "System stable", type: "check" },
  ]);

  return (
    <div className="min-h-screen bg-gray-50 p-6">
      <h1 className="text-3xl font-bold mb-6 text-gray-900 flex items-center gap-2">
        <Icon name="store" /> Retailer Dashboard
      </h1>

      <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
        <Card title="📦 Inventory Overview">
          <TinyBarChart />
          <p className="text-sm text-gray-600 mt-2">Product stock levels</p>
        </Card>

        <Card title="🚚 Delivery Status">
          <TinyLineChart />
          <p className="text-sm text-gray-600 mt-2">Weekly shipment data</p>
        </Card>

        <Card title="⚙️ System Health">
          <ul className="text-sm text-gray-700 list-disc ml-4">
            <li>API uptime: 99.9%</li>
            <li>Sync latency: 120ms</li>
            <li>Connected retailers: 48</li>
          </ul>
        </Card>
      </div>

      <Card title="⚠️ Alerts & Notifications">
        <ul className="space-y-1">
          {alerts.map((a) => (
            <li
              key={a.id}
              className={`p-2 rounded ${
                a.type === "alert" ? "bg-red-100 text-red-700" : "bg-green-100 text-green-700"
              }`}
            >
              <Icon name={a.type} /> {a.message}
            </li>
          ))}
        </ul>
      </Card>
    </div>
  );
}
