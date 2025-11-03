'use client';
import Link from 'next/link';

type Props = {
  title?: string;
  message?: string;
  onRetry?: () => void;
  showHome?: boolean;
  details?: string;
};

export default function ErrorCard({
  title = 'Something went wrong',
  message = 'Please try again.',
  onRetry,
  showHome = true,
  details,
}: Props) {
  return (
    <div className="mx-auto max-w-md rounded-2xl border p-6 text-center shadow-sm">
      <h2 className="text-xl font-semibold">{title}</h2>
      <p className="mt-2 text-sm opacity-80">{message}</p>

      {onRetry && (
        <button
          onClick={onRetry}
          className="mt-4 rounded-xl border px-4 py-2 shadow hover:bg-gray-100"
        >
          Retry
        </button>
      )}

      {showHome && (
        <div className="mt-3">
          <Link href="/" className="text-sm text-violet-600 underline hover:text-violet-800">
            Go home
          </Link>
        </div>
      )}

      {details && (
        <pre className="mt-4 max-h-48 overflow-auto rounded-lg bg-neutral-100 p-3 text-left text-xs">
          {details}
        </pre>
      )}
    </div>
  );
}


