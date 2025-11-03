interface CircleButtonProps {
  label: string;
  onClick: () => void;
  disabled?: boolean;
  ariaLabel?: string;
  loading?: boolean;
}

export default function CircleButton({
  label,
  onClick,
  disabled = false,
  ariaLabel,
  loading = false,
}: CircleButtonProps) {
  return (
    <div
      className={`relative inline-flex items-center justify-center w-50 h-50 ${
        loading ? "p-3" : "p-0"
      }`}
      aria-busy={loading}
    >
      {loading && (
        <div
          className="absolute inset-0 rounded-full border-4 border-violet-300 border-t-transparent animate-spin"
          aria-hidden="true"
        />
      )}
      <button
        onClick={onClick}
        disabled={disabled || loading}
        aria-label={ariaLabel || label}
        className={`
          relative z-10 w-46 h-46 rounded-full text-lg transition-all duration-200 focus:outline-none focus:ring-4 focus:ring-violet-300 focus:ring-offset-2 whitespace-pre-line text-center
          ${
            disabled || loading
              ? "bg-violet-600 text-white opacity-70 cursor-not-allowed"
              : "bg-violet-600 text-white hover:bg-violet-700 hover:scale-105 active:scale-95 shadow-lg hover:shadow-xl"
          }
        `}
      >
        {label}
      </button>
    </div>
  );
}
