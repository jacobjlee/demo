import { useState } from "react";
import { useRouter } from "next/router";
import CircleButton from "../components/CircleButton";

export default function Daily() {
  const [isLoading, setIsLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const router = useRouter();

  const handleGetOutfit = async () => {
    if (isLoading) return;
    
    setIsLoading(true);
    setError(null);

    try {
      const today = new Date().toISOString().split('T')[0];
      const location = "Sydney, NSW, Australia";
      
      // Get user preferences from sessionStorage (set by ChatDock)
      const userPreferences = sessionStorage.getItem("userPreferences") || null;
      
      // Clear preferences after use (optional, comment out if you want to keep them)
      // sessionStorage.removeItem("userPreferences");

      const requestBody: any = {
        user_id: "anonymous",
        mode: "daily",
        topn: 1,
        context: {
          location: location,
          date: today,
          mode: "daily",
        },
      };
      
      // Add user preferences to context if available
      if (userPreferences) {
        requestBody.context.user_preferences = userPreferences;
      }

      const controller = new AbortController();
      const timeoutId = setTimeout(() => controller.abort(), 60000);
      
      const response = await fetch("/recommendations", {
        method: "POST",
        headers: {
          "Content-Type": "application/json",
        },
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

      if (!data.results || data.results.length === 0) {
        throw new Error("Backend returned no outfit results");
      }

      // Store original request parameters for regeneration
      sessionStorage.setItem("lastRecommendationRequest", JSON.stringify(requestBody));
      sessionStorage.setItem("outfitResults", JSON.stringify(data));
      router.push("/outfit_results");
    } catch (err: any) {
      console.error("Error fetching outfit recommendation:", err);
      
      let errorMessage = "Failed to generate outfit. Please try again.";
      
      if (err.name === "AbortError") {
        errorMessage = "Request timeout. Image generation may take longer (15-20s). Please try again.";
      } else if (err.message) {
        errorMessage = err.message;
      } else if (err instanceof TypeError && err.message.includes("fetch")) {
        errorMessage = "Cannot connect to backend. Please make sure the backend server is running on http://localhost:5000";
      }
      
      setError(errorMessage);
      setIsLoading(false);
    }
  };

  return (
    <div className="flex flex-col items-center justify-center min-h-[400px]">
      <div className="text-center mb-8">
        <h1 className="text-3xl font-bold text-gray-900">Daily Outfit</h1>
        <p className="text-gray-600 mt-2">
          Click the button below to get your personalized daily outfit
          recommendation based on the weather.
        </p>
      </div>
      {error && (
        <div className="mb-4 p-3 bg-red-50 border border-red-200 rounded-md text-red-700 text-sm max-w-md">
          {error}
        </div>
      )}
      <CircleButton
        label={isLoading ? "Generating" : "Generate Outfit"}
        onClick={handleGetOutfit}
        ariaLabel="Get daily outfit recommendation"
        loading={isLoading}
      />
    </div>
  );
}
