// frontend/pages/dashboard.tsx  (For App Router: frontend/app/dashboard/page.tsx)
'use client';
import { useMemo, useState, useRef, useEffect } from 'react';

type LogItem = { date: string; user: string };
type Notice = { id: number; text: string };
type AlertItem = { id: number; text: string };

export default function TechDashboard() {
  // Mock data
  const [logbook, setLogbook] = useState<LogItem>({ date: '2025-10-29', user: 'tech_member' });
  const [notices, setNotices] = useState<Notice[]>([
    { id: 1, text: 'System boot completed.' },
    { id: 2, text: 'Edge Node 17 registered.' },
  ]);
  const [alerts, setAlerts] = useState<AlertItem[]>([
    { id: 1, text: 'CPU usage high on Node-05.' },
    { id: 2, text: 'Disk nearing capacity on DB-01.' },
  ]);

  // States for action buttons
  const [isFetching, setIsFetching] = useState(false);
  const [isAnalyzing, setIsAnalyzing] = useState(false);
  const [toast, setToast] = useState<string | null>(null);
  const toastTimeoutRef = useRef<NodeJS.Timeout | null>(null);

  // Function to hide toast after a delay
  const hideToastLater = () => {
    if (toastTimeoutRef.current) {
      clearTimeout(toastTimeoutRef.current);
    }
    toastTimeoutRef.current = setTimeout(() => {
      setToast(null);
    }, 3000); // Hide after 3 seconds
  };

  // Cleanup timeout on unmount
  useEffect(() => {
    return () => {
      if (toastTimeoutRef.current) {
        clearTimeout(toastTimeoutRef.current);
      }
    };
  }, []);

  // Simulated API call: mocking external enterprise data connection
  const fetchLiveData = async () => {
    setIsFetching(true);
    setToast(null);
    await wait(1400); // Simulate API delay

    // Update logs and notifications with mock fetched data
    const now = new Date();
    setNotices(prev => [
      { id: Date.now(), text: `Pulled live metrics at ${fmtTime(now)} from external provider.` },
      ...prev,
    ]);
    setLogbook({ date: fmtDate(now), user: logbook.user });
    setIsFetching(false);
    setToast('Live data fetched successfully.');
    hideToastLater();
  };

  const analyzeTrends = async () => {
    setIsAnalyzing(true);
    setToast(null);
    await wait(1600); // Simulate processing delay

    // Mock analysis result: summarize or reduce existing alerts
    setAlerts(prev => {
      if (prev.length === 0) {
        return [{ id: Date.now(), text: 'No anomalies detected in last 24h.' }];
      }
      const head = prev[0];
      return [
        { id: Date.now(), text: `Analyzed: "${head.text}" trending down after throttling.` },
        ...prev.slice(1),
      ];
    });
    setIsAnalyzing(false);
    setToast('Trend analysis completed.');
    hideToastLater();
  };

  // Reusable actions list
  const actions = useMemo(
    () => [
      { label: 'Fetch Live Data', busy: isFetching, onClick: fetchLiveData },
      { label: 'Analyze Trends', busy: isAnalyzing, onClick: analyzeTrends },
    ],
    [isFetching, isAnalyzing]
  );

  return (
    <main className="min-h-screen bg-white px-6 py-8">
      <div className="mx-auto max-w-7xl">
        {/* Three main columns */}
        <div className="grid grid-cols-1 gap-6 md:grid-cols-3">
          <Card title="Logbook">
            <div className="grid grid-cols-2 gap-4 text-sm">
              <div className="space-y-1">
                <div className="opacity-60">DATE</div>
                <div>{logbook.date}</div>
              </div>
              <div className="space-y-1">
                <div className="opacity-60">USER</div>
                <div>{logbook.user}</div>
              </div>
            </div>
          </Card>

          <Card title="Notification">
            <ul className="list-disc space-y-2 pl-5 text-sm leading-relaxed">
              {notices.map(n => (
                <li key={n.id}>{n.text}</li>
              ))}
            </ul>
          </Card>

          <Card title="Alert">
            <ul className="space-y-2 text-sm leading-relaxed">
              {alerts.map(a => (
                <li key={a.id}>
                  <span className="opacity-60">Warning:</span> {a.text}
                </li>
              ))}
            </ul>
          </Card>
        </div>

        {/* Right-side action buttons */}
        <div className="mt-8 flex justify-center md:justify-end">
          <div className="flex flex-col gap-6 md:items-end">
            {actions.map(a => (
              <ActionButton key={a.label} label={a.label} busy={a.busy} onClick={a.onClick} />
            ))}
          </div>
        </div>

        {/* Reserved area at the bottom (for charts or future visualizations) */}
        <div className="mt-10 h-72 rounded-2xl border border-neutral-200" />

        {/* Simple toast message */}
        {toast && (
          <div className="fixed bottom-6 left-1/2 z-50 -translate-x-1/2 rounded-xl border border-neutral-200 bg-white px-4 py-2 shadow">
            {toast}
          </div>
        )}
      </div>
    </main>
  );
}

/* Reusable card component */
function Card(props: { title: string; children: React.ReactNode }) {
  return (
    <section className="rounded-2xl border border-neutral-200 shadow-sm">
      <header className="border-b border-neutral-200 p-4 text-center text-base">
        {props.title}
      </header>
      <div className="p-5">{props.children}</div>
    </section>
  );
}

/* Reusable action button (supports busy/loading state) */
function ActionButton({
  label,
  onClick,
  busy,
}: {
  label: string;
  onClick: () => void;
  busy?: boolean;
}) {
  return (
    <button
      onClick={onClick}
      disabled={busy}
      className="w-56 rounded-2xl border border-neutral-300 px-6 py-4 shadow-sm transition hover:bg-neutral-50 active:scale-[0.99] disabled:cursor-not-allowed disabled:opacity-60"
    >
      <div className="flex items-center justify-center gap-2">
        {busy && <Spinner />}
        <span>{busy ? 'Working...' : label}</span>
      </div>
    </button>
  );
}

/* Simple inline spinner (no external library needed) */
function Spinner() {
  return (
    <span
      className="inline-block h-4 w-4 animate-spin rounded-full border-2 border-neutral-400 border-t-transparent"
      aria-hidden="true"
    />
  );
}

/* Utility helpers */
function wait(ms: number) {
  return new Promise(res => setTimeout(res, ms));
}
function fmtTime(d: Date) {
  return d.toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' });
}
function fmtDate(d: Date) {
  return d.toISOString().slice(0, 10);
}
