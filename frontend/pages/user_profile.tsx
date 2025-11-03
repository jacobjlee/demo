// pages/user_profile.tsx
import Head from "next/head";
import Header from "../components/Header";
import { useRef, useState, useCallback, useEffect } from "react";

type Outfit = {
  id: string;
  title: string;
  imageUrl: string;
  notes?: string;
};

type Mode = "display" | "shopping";

const BRAND_URLS = [
  "https://www.zara.com/",
  "https://www.hm.com/",
  "https://www.uniqlo.com/",
  "https://www.asos.com/",
  "https://www.nike.com/",
  "https://www.adidas.com/",
  "https://www.shein.com/",
];

function WardrobeCarousel({
  items,
  mode,
  onItemClick,
}: {
  items: Outfit[];
  mode: Mode;
  onItemClick: (item: Outfit) => void;
}) {
  const scrollerRef = useRef<HTMLDivElement | null>(null);

  return (
    <div>
      <div
        ref={scrollerRef}
        className="flex snap-x snap-mandatory gap-4 overflow-x-auto scroll-smooth px-1 py-2"
      >
        {items.length === 0 ? (
          <div className="text-sm text-gray-500">No saved outfits yet.</div>
        ) : (
          items.map((o) => (
            <div
              key={o.id}
              data-card
              onClick={mode === "shopping" ? () => onItemClick(o) : undefined}
              className={`w-56 shrink-0 snap-start rounded-xl border border-gray-200 bg-white shadow-sm transition
                ${mode === "shopping" 
                  ? "cursor-pointer hover:shadow-md hover:-translate-y-0.5 active:scale-[0.98]" 
                  : "cursor-default"}`}
            >
              <div className="aspect-[4/5] bg-gray-100 overflow-hidden rounded-t-xl">
                {/* eslint-disable-next-line @next/next/no-img-element */}
                <img
                  src={o.imageUrl}
                  alt={o.title}
                  className="h-full w-full object-cover"
                />
              </div>
              <div className="p-3">
                <div className="font-medium text-gray-900 line-clamp-1">
                  {o.title}
                </div>
                {o.notes ? (
                  <div className="mt-1 text-sm text-gray-600 line-clamp-2">
                    {o.notes}
                  </div>
                ) : null}
              </div>
            </div>
          ))
        )}
      </div>
    </div>
  );
}

export default function UserProfile() {
  const [mode, setMode] = useState<Mode>("display"); // Display / Shopping

  const userName = "Otis";

  // Load saved outfits from backend API
  const [savedOutfits, setSavedOutfits] = useState<Outfit[]>([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    // Load saved outfits from backend when component mounts
    const loadSavedOutfits = async () => {
      try {
        const userId = "anonymous"; // TODO: Get from auth context
        
        const response = await fetch(`/api/wardrobe/outfits?user_id=${userId}`, {
          headers: {
            "X-User-Id": userId,
          },
        });

        if (!response.ok) {
          throw new Error(`HTTP ${response.status}`);
        }

        const data = await response.json();
        console.log("[USER_PROFILE] Loaded saved outfits from backend:", data);

        // Convert backend format to frontend Outfit format
        const outfits: Outfit[] = (data || []).map((outfit: any) => {
          // Build title from items or name
          let title = outfit.name || "Saved Outfit";
          if (outfit.items && outfit.items.length > 0) {
            const itemNames = outfit.items.slice(0, 3).map((item: any) => item.name.split(" ")[0]);
            title = itemNames.join(" + ");
          }
          
          // Use saved explanation if available, otherwise build notes from items
          let notes = outfit.explanation || "";
          if (!notes && outfit.items && outfit.items.length > 0) {
            notes = outfit.items.map((item: any) => {
              let desc = item.name;
              if (item.color) desc += ` (${item.color})`;
              return desc;
            }).join(", ");
          }
          
          // Use saved image_url if available, otherwise use placeholder
          const imageUrl = outfit.image_url || "https://via.placeholder.com/400x500?text=Wardrobe+Outfit";
          
          return {
            id: `outfit-${outfit.id}`,
            title: title,
            imageUrl: imageUrl,
            notes: notes,
          };
        });

        console.log("[USER_PROFILE] Converted to frontend format:", outfits.length, "outfits");
        setSavedOutfits(outfits);
      } catch (err) {
        console.error("[USER_PROFILE] Error loading saved outfits from backend:", err);
        setSavedOutfits([]);
      } finally {
        setLoading(false);
      }
    };

    loadSavedOutfits();
  }, []);

  // click handler: only acts in shopping mode
  const handleItemClick = useCallback(
    (item: Outfit) => {
      if (mode !== "shopping") return;
      const url = BRAND_URLS[Math.floor(Math.random() * BRAND_URLS.length)];
      if (typeof window !== "undefined") window.open(url, "_blank");
    },
    [mode]
  );

  return (
    <>
      <Head>
        <title>User Profile</title>
      </Head>
      <Header />
      <div className="mx-auto max-w-5xl px-4 pt-8">
        {/* top section */}
        <div className="flex flex-col items-center text-center">
          <div className="mb-4 h-32 w-32 rounded-full bg-gradient-to-br from-indigo-500 to-purple-500 p-[3px]">
            <div className="flex h-full w-full items-center justify-center rounded-full bg-white text-5xl">
              👤
            </div>
          </div>
          <h1 className="text-2xl font-semibold">Welcome back, {userName}</h1>
          <p className="mt-2 text-gray-600">
            Here is your wardrobe and saved looks.
          </p>
        </div>

        {/* wardrobe header + mode switch */}
        <section className="mt-6">
          <div className="mb-3 flex items-center justify-between">
            <h2 className="text-xl font-semibold">Wardrobe</h2>

            {/* Simple D / S switch */}
            <div className="inline-flex rounded-full border border-gray-200 p-1 bg-white shadow-sm">
              <button
                onClick={() => setMode("display")}
                className={`px-3 py-1.5 rounded-full text-sm transition ${
                  mode === "display"
                    ? "bg-black text-white"
                    : "hover:bg-gray-100 text-gray-700"
                }`}
                aria-pressed={mode === "display"}
              >
                Display
              </button>
              <button
                onClick={() => setMode("shopping")}
                className={`px-3 py-1.5 rounded-full text-sm transition ${
                  mode === "shopping"
                    ? "bg-black text-white"
                    : "hover:bg-gray-100 text-gray-700"
                }`}
                aria-pressed={mode === "shopping"}
              >
                Shopping
              </button>
            </div>
          </div>
          {loading ? (
            <div className="text-center py-8">
              <div className="inline-block h-6 w-6 animate-spin rounded-full border-2 border-violet-600 border-t-transparent"></div>
              <p className="mt-2 text-sm text-gray-600">Loading saved outfits...</p>
            </div>
          ) : (
            <>
              <WardrobeCarousel
                items={savedOutfits}
                mode={mode}
                onItemClick={handleItemClick}
              />
              {mode === "shopping" && (
                <p className="mt-2 text-xs text-gray-500">
                  Shopping mode enabled: clicking an item opens a random brand
                  website in a new tab.
                </p>
              )}
            </>
          )}
        </section>
      </div>
    </>
  );
}
