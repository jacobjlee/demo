import Head from "next/head";
import { useEffect, useMemo, useState } from "react";
import { useRouter } from "next/router";
import Header from "../components/Header";
import ChatDock from "../components/ChatDock";

type Outfit = {
  id: string;
  title: string;
  imageUrl: string;
  notes?: string;
};

type OutfitResult = {
  weather: string;
  minTempC: number;
  maxTempC: number;
  outfits: Outfit[];
};

type WeatherGroup = {
  label: string;
  minTempC: number;
  maxTempC: number;
  outfits: Outfit[];
};

function getWeatherIcon(label: string): string {
  const l = label.toLowerCase();
  if (l.includes("sun")) return "☀️";
  if (l.includes("cloud")) return "☁️";
  if (l.includes("rain")) return "🌧️";
  if (l.includes("snow")) return "❄️";
  if (l.includes("wind")) return "🌬️";
  return "🌡️";
}

function OutfitCard({
  outfit,
  selected,
  onSelect,
}: {
  outfit: Outfit;
  selected: boolean;
  onSelect: () => void;
}) {
  return (
    <button
      type="button"
      onClick={onSelect}
      aria-pressed={selected}
      className={
        "w-full text-left rounded-xl border bg-white shadow-sm overflow-hidden transition-shadow focus:outline-none focus-visible:ring-2 focus-visible:ring-gray-300 " +
        (selected
          ? "border-violet-500 ring-2 ring-violet-500"
          : "border-gray-200")
      }
    >
      <div className="aspect-[4/5] bg-gray-100">
        {/* Placeholder image */}
        {/* eslint-disable-next-line @next/next/no-img-element */}
        <img
          src={outfit.imageUrl}
          alt={outfit.title}
          className="h-full w-full object-cover"
        />
      </div>
      <div className="p-3 h-24 flex flex-col justify-start">
        <h4 className="font-medium text-gray-900">{outfit.title}</h4>
        {outfit.notes ? (
          <p className="mt-1 text-sm text-gray-600 line-clamp-2">
            {outfit.notes}
          </p>
        ) : null}
      </div>
    </button>
  );
}

// Backend API response types
type BackendItem = {
  sku?: string;
  name: string;
  category: string;
  color?: string;
  price: number;
};

type BackendOutfit = {
  items: BackendItem[];
  price: number;
  violations?: any[];
  explanation?: string;
  score?: number;
  image_url?: string;
};

type BackendWeather = {
  temp_min: number;
  temp_max: number;
  rain_prob: number;
  wind: number;
};

type BackendWeatherGroup = {
  weather: BackendWeather;
  results: BackendOutfit[];
  date?: string;
};

type BackendResponse = {
  client_req_id: string;
  results?: BackendOutfit[];  // For single weather (daily mode)
  weather_groups?: BackendWeatherGroup[];  // For multiple weather scenarios (travel mode)
  packing?: any[];
  weather?: BackendWeather | null;
  image_note?: string;  // Note about image generation behavior
};

function getWeatherLabel(weather: BackendWeather | null | undefined): string {
  if (!weather) return "Unknown";
  const { temp_min, temp_max, rain_prob } = weather;
  
  if (rain_prob > 0.5) return "Rainy";
  if (temp_max < 10) return "Cold";
  if (temp_max > 25) return "Sunny";
  if (temp_max < 18) return "Cool";
  return "Cloudy";
}

function formatOutfitTitle(items: BackendItem[]): string {
  if (items.length === 0) return "Empty Outfit";
  // Create a title from the first few items
  const itemNames = items.slice(0, 3).map(item => item.name.split(" ")[0]);
  return itemNames.join(" + ");
}

function formatOutfitNotes(outfit: BackendOutfit): string {
  if (outfit.explanation) {
    return outfit.explanation;
  }
  // Create notes from items
  const itemDescriptions = outfit.items.map(item => {
    let desc = item.name;
    if (item.color) desc += ` (${item.color})`;
    return desc;
  });
  return itemDescriptions.join(", ");
}

// Fallback mock data when API fails
function getMockData(): BackendResponse {
  return {
    client_req_id: "mock-fallback",
    weather: {
      temp_min: 15,
      temp_max: 22,
      rain_prob: 0.1,
      wind: 10,
    },
    results: [
      {
        items: [
          { name: "White Cotton T-Shirt", category: "tops", price: 29.99 },
          { name: "Blue Denim Jeans", category: "bottoms", price: 79.99 },
          { name: "White Sneakers", category: "shoes", price: 99.99 },
        ],
        price: 209.97,
        explanation: "A classic casual outfit perfect for sunny days. The white t-shirt pairs well with denim jeans and comfortable sneakers.",
      },
      {
        items: [
          { name: "Striped Button Shirt", category: "tops", price: 49.99 },
          { name: "Khaki Chino Pants", category: "bottoms", price: 69.99 },
          { name: "Brown Leather Shoes", category: "shoes", price: 129.99 },
        ],
        price: 249.97,
        explanation: "A smart casual look with a striped shirt and khaki chinos. Perfect for a relaxed yet polished appearance.",
      },
      {
        items: [
          { name: "Gray Hoodie", category: "tops", price: 59.99 },
          { name: "Black Joggers", category: "bottoms", price: 49.99 },
          { name: "Running Shoes", category: "shoes", price: 119.99 },
        ],
        price: 229.97,
        explanation: "Comfortable and stylish athletic wear. Great for an active day or casual outings.",
      },
    ],
  };
}

export default function OutfitResults() {
  const router = useRouter();
  const [apiData, setApiData] = useState<BackendResponse | null>(null);
  const [loading, setLoading] = useState(true);
  const [usingMockData, setUsingMockData] = useState(false);
  const [isRegenerating, setIsRegenerating] = useState(false);
  const [regenerateError, setRegenerateError] = useState<string | null>(null);

  // Load data from sessionStorage on mount, fallback to mock data
  useEffect(() => {
    try {
      const stored = sessionStorage.getItem("outfitResults");
      
      if (stored) {
        const data = JSON.parse(stored) as BackendResponse;
        
        // Check for travel mode (weather_groups) or daily mode (results)
        const hasResults = data.results && data.results.length > 0;
        const hasWeatherGroups = data.weather_groups && data.weather_groups.length > 0;
        
        // Debug: log packing list data
        if (data.packing) {
          console.log("[OUTFIT_RESULTS] Packing list found:", data.packing.length, "items");
        } else {
          console.log("[OUTFIT_RESULTS] No packing list in response");
        }
        
        if (hasResults || hasWeatherGroups) {
          setApiData(data);
          setLoading(false);
          return;
        }
      }
      
      // No valid data in sessionStorage, use mock data as fallback
      console.warn("No valid API data found, using fallback mock data");
      setApiData(getMockData());
      setUsingMockData(true);
      setLoading(false);
    } catch (err) {
      console.error("Error loading outfit results:", err);
      // On error, use mock data as fallback
      setApiData(getMockData());
      setUsingMockData(true);
      setLoading(false);
    }
  }, []);

  // Convert backend data to frontend format
  const data: OutfitResult[] = useMemo(() => {
    if (!apiData) return [];

    // Handle travel mode: weather_groups
    if (apiData.weather_groups && apiData.weather_groups.length > 0) {
      return apiData.weather_groups.map((wg, groupIndex) => {
        const weather = wg.weather;
        const weatherLabel = getWeatherLabel(weather);
        const outfits: Outfit[] = (wg.results || []).map((outfit, index) => ({
          id: `weather-${groupIndex}-outfit-${index}`,
          title: formatOutfitTitle(outfit.items),
          imageUrl: outfit.image_url || "https://via.placeholder.com/400x500?text=No+Image",
          notes: formatOutfitNotes(outfit),
        }));

        return {
          weather: weatherLabel,
          minTempC: Math.round(weather.temp_min),
          maxTempC: Math.round(weather.temp_max),
          outfits: outfits,
        };
      });
    }

    // Handle daily mode: single weather + results
    if (apiData.weather && apiData.results) {
      const weather = apiData.weather;
      const weatherLabel = getWeatherLabel(weather);
      
      const outfits: Outfit[] = (apiData.results || []).map((outfit, index) => ({
        id: `outfit-${index}`,
        title: formatOutfitTitle(outfit.items),
        imageUrl: outfit.image_url || "https://via.placeholder.com/400x500?text=No+Image",
        notes: formatOutfitNotes(outfit),
      }));

      return [
        {
          weather: weatherLabel,
          minTempC: Math.round(weather.temp_min),
          maxTempC: Math.round(weather.temp_max),
          outfits: outfits,
        },
      ];
    }

    return [];
  }, [apiData]);

  // Build weather groups from data (handles both daily and travel mode)
  const weatherGroups: WeatherGroup[] = useMemo(() => {
    if (data.length === 0) return [];
    
    const map = new Map<string, WeatherGroup>();
    for (const day of data) {
      if (!map.has(day.weather)) {
        map.set(day.weather, {
          label: day.weather,
          minTempC: day.minTempC,
          maxTempC: day.maxTempC,
          outfits: [],
        });
      }
      const grp = map.get(day.weather)!;
      grp.minTempC = Math.min(grp.minTempC, day.minTempC);
      grp.maxTempC = Math.max(grp.maxTempC, day.maxTempC);
      grp.outfits.push(...day.outfits);
    }
    return Array.from(map.values());
  }, [data]);

  // Track selected outfit ids per weather label
  const [selectedByWeather, setSelectedByWeather] = useState<
    Record<string, string[]>
  >({});
  const totalSelected = useMemo(() => {
    return Object.values(selectedByWeather).reduce(
      (sum, ids) => sum + (ids?.length ?? 0),
      0
    );
  }, [selectedByWeather]);

  // Accordion expand/collapse per weather
  const [expandedByWeather, setExpandedByWeather] = useState<
    Record<string, boolean>
  >({});

  // Initialize newly seen groups as expanded
  useEffect(() => {
    setExpandedByWeather((prev) => {
      const next = { ...prev } as Record<string, boolean>;
      for (const g of weatherGroups) {
        if (typeof next[g.label] === "undefined") next[g.label] = true;
      }
      return next;
    });
  }, [weatherGroups]);

  // Extract packing list from API data
  const packingList = useMemo(() => {
    if (!apiData) {
      console.log("[PACKING] No apiData");
      return null;
    }
    if (!apiData.packing) {
      console.log("[PACKING] No packing field in apiData");
      return null;
    }
    if (!Array.isArray(apiData.packing)) {
      console.log("[PACKING] packing is not an array:", typeof apiData.packing);
      return null;
    }
    if (apiData.packing.length === 0) {
      console.log("[PACKING] packing array is empty");
      return null;
    }
    console.log("[PACKING] Packing list extracted:", apiData.packing.length, "items");
    return apiData.packing;
  }, [apiData]);

  // Modal state
  const [showSaveModal, setShowSaveModal] = useState(false);
  const [isSaving, setIsSaving] = useState(false);

  // Helper function to regenerate with optional user preferences
  const regenerateWithPreferences = async (userPreferences?: string) => {
    try {
      // Get original request from sessionStorage
      const storedRequest = sessionStorage.getItem("lastRecommendationRequest");
      if (!storedRequest) {
        setRegenerateError("Cannot regenerate: original request not found. Please go back and generate again.");
        return;
      }

      setIsRegenerating(true);
      setRegenerateError(null);

      const requestBody = JSON.parse(storedRequest);
      
      // Update user preferences if provided
      if (userPreferences) {
        if (!requestBody.context) {
          requestBody.context = {};
        }
        requestBody.context.user_preferences = userPreferences;
      }
      
      const mode = requestBody.mode || requestBody.context?.mode || "daily";

      // Use appropriate API endpoint based on mode
      // Travel mode needs absolute URL to bypass Next.js proxy timeout
      const backendUrl = process.env.NEXT_PUBLIC_BACKEND_URL || "http://localhost:5000";
      const apiUrl = mode === "travel" 
        ? `${backendUrl}/recommendations/`
        : "/recommendations";

      const controller = new AbortController();
      const timeoutDuration = mode === "travel" ? 300000 : 60000; // 5 min for travel, 1 min for daily
      const timeoutId = setTimeout(() => controller.abort(), timeoutDuration);

      const response = await fetch(apiUrl, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(requestBody),
        signal: controller.signal,
      });

      clearTimeout(timeoutId);

      if (!response.ok) {
        const errorText = await response.text().catch(() => "Unknown error");
        let errorData: any = {};
        try {
          errorData = JSON.parse(errorText);
        } catch {
          errorData = { error: errorText || `HTTP error! status: ${response.status}` };
        }
        throw new Error(errorData.error || errorData.message || `HTTP error! status: ${response.status}`);
      }

      const data = await response.json();

      // Check for valid results
      const hasResults = data.results && data.results.length > 0;
      const hasWeatherGroups = data.weather_groups && data.weather_groups.length > 0;

      if (!hasResults && !hasWeatherGroups) {
        throw new Error("Backend returned no outfit results");
      }

      // Update sessionStorage with new request (including preferences if any)
      sessionStorage.setItem("lastRecommendationRequest", JSON.stringify(requestBody));
      // Update sessionStorage and state with new results
      sessionStorage.setItem("outfitResults", JSON.stringify(data));
      setApiData(data);
      setUsingMockData(false);
      setRegenerateError(null);

      // Clear previous selections when regenerating
      setSelectedByWeather({});

      // Scroll to top to show new results
      window.scrollTo({ top: 0, behavior: "smooth" });
    } catch (err: any) {
      console.error("Error regenerating outfit recommendation:", err);

      let errorMessage = "Failed to regenerate outfit. Please try again.";
      
      if (err.name === "AbortError") {
        errorMessage = "Request timeout. Please try again.";
      } else if (err.message) {
        errorMessage = err.message;
      } else if (err instanceof TypeError && err.message.includes("fetch")) {
        errorMessage = "Cannot connect to backend. Please make sure the backend server is running.";
      }
      
      setRegenerateError(errorMessage);
    } finally {
      setIsRegenerating(false);
    }
  };

  // Handle regeneration without preferences (using original request)
  const handleRegenerate = async () => {
    await regenerateWithPreferences();
  };

  // Handle chat message - regenerate with user preferences
  const handleChatSend = async (message: string) => {
    await regenerateWithPreferences(message);
  };

  // Get selected outfits data
  const getSelectedOutfits = (): Outfit[] => {
    const selectedOutfits: Outfit[] = [];
    
    for (const group of weatherGroups) {
      const selectedIds = selectedByWeather[group.label] || [];
      for (const outfit of group.outfits) {
        if (selectedIds.includes(outfit.id)) {
          selectedOutfits.push(outfit);
        }
      }
    }
    
    return selectedOutfits;
  };

  // Save selected outfits to backend (wardrobe_items + saved_outfits)
  const handleSaveOutfits = async () => {
    const selectedOutfits = getSelectedOutfits();
    
    console.log("[OUTFIT_RESULTS] handleSaveOutfits called, selectedOutfits:", selectedOutfits);
    
    if (selectedOutfits.length === 0) {
      console.warn("[OUTFIT_RESULTS] No outfits selected, cannot save");
      return;
    }

    if (!apiData) {
      console.error("[OUTFIT_RESULTS] No API data available to get item details");
      return;
    }

    const userId = "anonymous"; // TODO: Get from auth context

    // Collect all outfits from either results or weather_groups
    const allBackendOutfits: BackendOutfit[] = [];
    if (apiData.results) {
      allBackendOutfits.push(...apiData.results);
    }
    if ((apiData as any).weather_groups) {
      for (const group of (apiData as any).weather_groups) {
        if (group.results) {
          allBackendOutfits.push(...group.results);
        }
      }
    }

    if (allBackendOutfits.length === 0) {
      console.error("[OUTFIT_RESULTS] No backend outfits found in API data");
      return;
    }

    // Save each selected outfit
    const savePromises = selectedOutfits.map(async (frontendOutfit) => {
      try {
        // Find the original backend outfit data
        // ID format: "outfit-{index}" for daily mode, or "weather-{groupIndex}-outfit-{outfitIndex}" for travel mode
        let backendOutfit: BackendOutfit | null = null;
        
        if (frontendOutfit.id.startsWith("weather-")) {
          // Travel mode: weather-{groupIndex}-outfit-{outfitIndex}
          const match = frontendOutfit.id.match(/weather-(\d+)-outfit-(\d+)/);
          if (match) {
            const groupIndex = parseInt(match[1], 10);
            const outfitIndex = parseInt(match[2], 10);
            const weatherGroups = (apiData as any).weather_groups;
            if (weatherGroups && weatherGroups[groupIndex] && weatherGroups[groupIndex].results) {
              backendOutfit = weatherGroups[groupIndex].results[outfitIndex];
            }
          }
        } else {
          // Daily mode: outfit-{index}
          const match = frontendOutfit.id.match(/outfit-(\d+)/);
          if (match) {
            const outfitIndex = parseInt(match[1], 10);
            backendOutfit = allBackendOutfits[outfitIndex];
          }
        }
        
        if (!backendOutfit || !backendOutfit.items) {
          console.warn(`[OUTFIT_RESULTS] Backend outfit not found or has no items for id: ${frontendOutfit.id}`);
          return null;
        }

        // Step 1: Add items to wardrobe (if not already there)
        console.log(`[OUTFIT_RESULTS] Adding ${backendOutfit.items.length} items to wardrobe...`);
        const itemsResponse = await fetch("/api/wardrobe/items/batch", {
          method: "POST",
          headers: {
            "Content-Type": "application/json",
            "X-User-Id": userId,
          },
          body: JSON.stringify({
            items: backendOutfit.items.map(item => ({
              sku: item.sku || null,
              name: item.name,
              category: item.category,
              color: item.color || null,
              price: item.price,
            })),
          }),
        });

        if (!itemsResponse.ok) {
          const errorData = await itemsResponse.json().catch(() => ({ error: "Unknown error" }));
          throw new Error(`Failed to add items to wardrobe: ${errorData.error || `HTTP ${itemsResponse.status}`}`);
        }

        const itemsResult = await itemsResponse.json();
        const wardrobeItemIds = itemsResult.itemIds || [];
        console.log(`[OUTFIT_RESULTS] ✅ Added items to wardrobe, got ${wardrobeItemIds.length} item IDs`);

        // Validate that we have item IDs
        if (!wardrobeItemIds || wardrobeItemIds.length === 0) {
          throw new Error(`No items were added to wardrobe. Make sure items have valid data (name, category).`);
        }

        // Step 2: Save outfit with wardrobe item IDs, image_url, and explanation
        console.log(`[OUTFIT_RESULTS] Saving outfit with ${wardrobeItemIds.length} item IDs...`);
        const outfitResponse = await fetch("/api/wardrobe/save-outfit", {
          method: "POST",
          headers: {
            "Content-Type": "application/json",
            "X-User-Id": userId,
          },
          body: JSON.stringify({
            itemIds: wardrobeItemIds,
            name: frontendOutfit.title || null,
            image_url: backendOutfit.image_url || frontendOutfit.imageUrl || null,
            explanation: backendOutfit.explanation || frontendOutfit.notes || null,
          }),
        });

        if (!outfitResponse.ok) {
          const errorData = await outfitResponse.json().catch(() => ({ error: "Unknown error" }));
          throw new Error(`Failed to save outfit: ${errorData.error || `HTTP ${outfitResponse.status}`}`);
        }

        const outfitResult = await outfitResponse.json();
        console.log(`[OUTFIT_RESULTS] ✅ Saved outfit "${frontendOutfit.title}" to backend:`, outfitResult);
        return outfitResult;
      } catch (err: any) {
        console.error(`[OUTFIT_RESULTS] ❌ Failed to save outfit "${frontendOutfit.title}":`, err);
        throw err;
      }
    });

    try {
      const results = await Promise.all(savePromises);
      const successful = results.filter(r => r !== null).length;
      console.log(`[OUTFIT_RESULTS] ✅ Successfully saved ${successful} outfit(s) to backend`);
      return results;
    } catch (err) {
      console.error("[OUTFIT_RESULTS] Error saving outfits to backend:", err);
      throw err;
    }
  };
  return (
    <>
      <Head>
        <title>Outfit Results</title>
      </Head>
      <Header />
      <div className="mx-auto max-w-6xl px-4 py-8 pb-24">
        {loading && (
          <div className="text-center py-12">
            <div className="inline-block h-8 w-8 animate-spin rounded-full border-4 border-violet-600 border-t-transparent"></div>
            <p className="mt-4 text-gray-600">Loading outfit results...</p>
          </div>
        )}

        {!loading && (
          <>
            <div className="sticky top-0 z-30 -mx-4 mb-6 flex items-center justify-between border-b border-gray-200 bg-white/90 px-4 py-3 backdrop-blur supports-[backdrop-filter]:bg-white/60">
              <div>
                <h1 className="text-2xl font-semibold">Outfit Results</h1>
                {usingMockData && (
                  <p className="text-xs text-amber-600 mt-1">
                    Showing sample outfits (API data unavailable)
                  </p>
                )}
              </div>
              <div className="flex items-center gap-3">
                <div className="text-xs text-gray-600">
                  {totalSelected} Outfit{totalSelected === 1 ? "" : "s"} Selected
                </div>
                <button
                  type="button"
                  className="text-sm rounded-md border border-gray-300 px-4 py-2 shadow-sm hover:bg-gray-50 disabled:opacity-50 disabled:cursor-not-allowed"
                  onClick={handleRegenerate}
                  disabled={isRegenerating}
                >
                  {isRegenerating ? (
                    <>
                      <span className="inline-block h-4 w-4 animate-spin rounded-full border-2 border-gray-600 border-t-transparent mr-2"></span>
                      Regenerating...
                    </>
                  ) : (
                    "🔄 Regenerate"
                  )}
                </button>
                <button
                  type="button"
                  className="text-sm rounded-md border px-4 py-2 shadow-sm hover:bg-gray-50"
                  onClick={() => setShowSaveModal(true)}
                >
                  Save Outfits
                </button>
              </div>
            </div>

            {/* Regeneration Error Message */}
            {regenerateError && (
              <div className="mb-4 p-3 bg-red-50 border border-red-200 rounded-md text-red-700 text-sm">
                {regenerateError}
                <button
                  type="button"
                  className="ml-2 text-red-600 hover:text-red-800 underline"
                  onClick={() => setRegenerateError(null)}
                >
                  Dismiss
                </button>
              </div>
            )}

            {/* Regeneration Loading Overlay */}
            {isRegenerating && (
              <div className="mb-4 p-4 bg-blue-50 border border-blue-200 rounded-md text-blue-700 text-sm">
                <div className="flex items-center gap-3">
                  <span className="inline-block h-5 w-5 animate-spin rounded-full border-2 border-blue-600 border-t-transparent"></span>
                  <span>Generating new recommendations... This may take a moment.</span>
                </div>
              </div>
            )}

        {showSaveModal && (
          <div
            className="fixed inset-0 z-40 flex items-center justify-center px-4"
            role="dialog"
            aria-modal="true"
          >
            <div
              className="fixed inset-0 bg-black/40"
              onClick={() => {
                if (!isSaving) setShowSaveModal(false);
              }}
            />
            <div className="relative z-10 w-full max-w-md rounded-xl border border-gray-200 bg-white shadow-xl">
              <div className="flex items-start justify-between p-4">
                <div>
                  <h3 className="text-lg font-medium text-gray-900">
                    Save Outfits
                  </h3>
                </div>
                <button
                  type="button"
                  aria-label="Close"
                  className="rounded-md p-2.5 pt-0 text-2xl leading-none text-gray-500"
                  onClick={() => {
                    if (!isSaving) setShowSaveModal(false);
                  }}
                >
                  ×
                </button>
              </div>
              <div className="p-4 pt-0 flex flex-col items-center">
                <p className="mt-3 mb-6 text-sm text-gray-600 text-center">
                  {totalSelected === 0
                    ? "Select at least 1 outfit to save your result."
                    : totalSelected === 1
                    ? `Hit the 'Save' button to store 1 outfit in your wardrobe.`
                    : `Hit the 'Save' button to store ${totalSelected} outfits in your wardrobe.`}
                </p>
                <button
                  type="button"
                  className="inline-flex items-center gap-2 rounded-md border border-violet-600 bg-violet-600 px-4 py-2 text-sm font-medium text-white shadow-sm hover:bg-violet-700 disabled:cursor-not-allowed disabled:opacity-70"
                  disabled={isSaving || totalSelected === 0}
                  onClick={async () => {
                    setIsSaving(true);
                    
                    try {
                      // Save selected outfits to backend
                      await handleSaveOutfits();
                      
                      // Show success and redirect
                      setTimeout(() => {
                        setIsSaving(false);
                        setShowSaveModal(false);
                        router.push("/user_profile");
                      }, 500);
                    } catch (err) {
                      console.error("[OUTFIT_RESULTS] Failed to save outfits:", err);
                      setIsSaving(false);
                      // Keep modal open so user can try again
                      alert(`Failed to save outfits: ${err instanceof Error ? err.message : "Please try again."}`);
                    }
                  }}
                >
                  {isSaving ? "Saving" : "Save"}
                  {isSaving && (
                    <span
                      className="h-4 w-4 animate-spin rounded-full border-2 border-white border-t-transparent"
                      aria-hidden
                    />
                  )}
                </button>
              </div>
            </div>
          </div>
            )}

            {/* Packing List Section (for travel mode) */}
            {packingList && packingList.length > 0 && (
              <section className="mb-10">
                <div className="rounded-lg border border-violet-200 bg-violet-50 p-6">
                  <div className="flex items-center gap-2 mb-4">
                    <span className="text-2xl">🧳</span>
                    <h2 className="text-xl font-semibold text-gray-900">Packing List</h2>
                  </div>
                  <p className="text-sm text-gray-600 mb-4">
                    Optimized packing suggestions based on your selected outfits
                  </p>
                  <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-3">
                    {packingList.map((item: any, index: number) => (
                      <div
                        key={index}
                        className="rounded-md border border-violet-200 bg-white p-3 shadow-sm"
                      >
                        <div className="flex items-start justify-between">
                          <div className="flex-1">
                            <h3 className="font-medium text-gray-900">
                              {item.name || "Item"}
                            </h3>
                            {item.reason && (
                              <p className="mt-1 text-xs text-gray-500">
                                {item.reason}
                              </p>
                            )}
                          </div>
                          <div className="ml-3 text-right">
                            <div className="text-lg font-semibold text-violet-600">
                              {item.qty || 1}
                            </div>
                            <div className="text-xs text-gray-500">qty</div>
                          </div>
                        </div>
                      </div>
                    ))}
                  </div>
                </div>
              </section>
            )}

            <div className="space-y-10">
          {weatherGroups.map((group) => (
            <section key={group.label} className="">
              <div className="rounded-lg border border-gray-200 bg-white shadow-sm overflow-hidden">
                <div
                  className="flex items-start justify-between gap-2 p-4 cursor-pointer"
                  role="button"
                  aria-expanded={expandedByWeather[group.label] ?? false}
                  tabIndex={0}
                  onKeyDown={(e) => {
                    if (e.key === "Enter" || e.key === " ") {
                      e.preventDefault();
                      setExpandedByWeather((prev) => ({
                        ...prev,
                        [group.label]: !(prev[group.label] ?? false),
                      }));
                    }
                  }}
                  onClick={() =>
                    setExpandedByWeather((prev) => ({
                      ...prev,
                      [group.label]: !(prev[group.label] ?? false),
                    }))
                  }
                >
                  <div className="text-left hover:bg-gray-50 rounded-md -m-1 p-1">
                    <div className="flex items-center gap-2">
                      <span className="text-xl" aria-hidden>
                        {getWeatherIcon(group.label)}
                      </span>
                      <span className="text-gray-700">
                        {expandedByWeather[group.label] ?? false ? "▾" : "▸"}
                      </span>
                      <h2 className="text-lg font-medium text-gray-900">
                        {group.label}
                      </h2>
                    </div>
                    <p className="mt-1 text-sm text-gray-600">
                      {group.minTempC}°C - {group.maxTempC}°C
                    </p>
                  </div>
                  {(() => {
                    const ids = group.outfits.map((o) => o.id);
                    const selectedIds = selectedByWeather[group.label] ?? [];
                    const allSelected =
                      ids.length > 0 &&
                      ids.every((id) => selectedIds.includes(id));
                    const toggleAll = () => {
                      setSelectedByWeather((prev) => ({
                        ...prev,
                        [group.label]: allSelected ? [] : ids,
                      }));
                    };
                    return (
                      <div
                        className="text-right"
                        onClick={(e) => e.stopPropagation()}
                      >
                        {ids.length === 0 ? (
                          <button
                            type="button"
                            disabled
                            className="text-sm rounded-md border border-red-300 px-3 py-1.5 shadow-sm bg-red-50 text-red-600 cursor-not-allowed"
                          >
                            Unavailable
                          </button>
                        ) : (
                          <>
                            <button
                              type="button"
                              onClick={toggleAll}
                              className="text-sm rounded-md border px-3 py-1.5 shadow-sm hover:bg-gray-50"
                            >
                              {allSelected ? "Deselect all" : "Select all"}
                            </button>
                            <div className="mt-1 text-xs text-gray-600">
                              {selectedIds.length} out of {ids.length} selected
                            </div>
                          </>
                        )}
                      </div>
                    );
                  })()}
                </div>
                {(expandedByWeather[group.label] ?? false) && (
                  <div className="border-t border-gray-100 p-4">
                    {group.outfits.length === 0 ? (
                      <p className="text-sm text-gray-500">
                        No outfits for this weather.
                      </p>
                    ) : (
                      <div className="flex justify-start gap-4">
                        {group.outfits.map((o) => {
                          const selectedIds =
                            selectedByWeather[group.label] ?? [];
                          const isSelected = selectedIds.includes(o.id);
                          const toggleOne = () => {
                            setSelectedByWeather((prev) => {
                              const current = prev[group.label] ?? [];
                              const next = isSelected
                                ? current.filter((id) => id !== o.id)
                                : [...current, o.id];
                              return { ...prev, [group.label]: next };
                            });
                          };
                          return (
                            <div
                              key={o.id}
                              className="w-64 sm:w-72 md:w-80 shrink-0"
                            >
                              <OutfitCard
                                outfit={o}
                                selected={isSelected}
                                onSelect={toggleOne}
                              />
                            </div>
                          );
                        })}
                      </div>
                    )}
                  </div>
                )}
              </div>
            </section>
          ))}
            </div>
          </>
        )}
      </div>

      {/* Fixed Chat Dock for customization */}
      <ChatDock 
        onSend={handleChatSend} 
        placeholder="Type your preferences to regenerate recommendations (e.g., 'more casual', 'warmer colors', 'business style')…"
      />
    </>
  );
}
