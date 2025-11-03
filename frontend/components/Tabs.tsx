import { useState, KeyboardEvent, useEffect, useRef } from "react";

interface TabsProps {
  active: "Daily" | "Travel";
  onChange: (tab: "Daily" | "Travel") => void;
}

export default function Tabs({ active, onChange }: TabsProps) {
  const [focusedIndex, setFocusedIndex] = useState(0);
  const buttonRefs = useRef<Array<HTMLButtonElement | null>>([]);

  const tabs = ["Daily", "Travel"] as const;

  const handleKeyDown = (event: KeyboardEvent<HTMLDivElement>) => {
    switch (event.key) {
      case "ArrowLeft":
        event.preventDefault();
        const prevIndex = focusedIndex > 0 ? focusedIndex - 1 : tabs.length - 1;
        setFocusedIndex(prevIndex);
        onChange(tabs[prevIndex]);
        break;
      case "ArrowRight":
        event.preventDefault();
        const nextIndex = focusedIndex < tabs.length - 1 ? focusedIndex + 1 : 0;
        setFocusedIndex(nextIndex);
        onChange(tabs[nextIndex]);
        break;
      case "Enter":
      case " ":
        event.preventDefault();
        onChange(tabs[focusedIndex]);
        break;
    }
  };

  // Note: We no longer force focus when clicking outside to avoid
  // interfering with dropdowns and other popovers on the page.

  // Ensure focus moves to the active tab when it changes via keyboard or click
  useEffect(() => {
    const idx = tabs.indexOf(active);
    const btn = buttonRefs.current[idx];
    btn?.focus();
    setFocusedIndex(idx);
  }, [active]);

  return (
    <div
      className="flex bg-gray-100 rounded-lg p-1"
      role="tablist"
      onKeyDown={handleKeyDown}
      tabIndex={0}
    >
      {tabs.map((tab, index) => (
        <button
          key={tab}
          role="tab"
          aria-selected={active === tab}
          className={`
            flex-1 px-4 py-2 text-sm font-medium rounded-md transition-all duration-200 focus:outline-none focus:ring-2 focus:ring-violet-500 focus:ring-offset-2
            ${
              active === tab
                ? "bg-white text-violet-600 shadow-sm"
                : "text-gray-600"
            }
          `}
          onClick={() => onChange(tab)}
          onFocus={() => setFocusedIndex(index)}
          ref={(el) => {
            buttonRefs.current[index] = el;
          }}
        >
          {tab}
        </button>
      ))}
    </div>
  );
}
