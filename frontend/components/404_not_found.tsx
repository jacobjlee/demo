import Link from 'next/link';
import ErrorCard from '../components/ErrorCard'; // 如果 tsconfig 有設定 @ 路徑，可改成 '@/components/ErrorCard'

export default function NotFound() {
  return (
    <main className="mx-auto max-w-3xl px-6 py-16">
      <ErrorCard
        title="Page not found (404)"
        message="The page you’re looking for doesn’t exist."
      />

      <div className="mt-6 text-center">
        <Link
          href="/"
          className="inline-block rounded-xl bg-violet-600 px-4 py-2 text-white hover:bg-violet-700"
        >
          Go home
        </Link>

        <Link
          href="/travel"
          className="ml-3 inline-block rounded-xl border px-4 py-2 hover:bg-gray-50"
        >
          Travel
        </Link>
      </div>
    </main>
  );
}
