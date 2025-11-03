import { useState } from "react";
import Image from "next/image";
import Head from "next/head";
import { useRouter } from "next/router";
import Header from "../components/Header";
import Tabs from "../components/Tabs";
import ChatDock from "../components/ChatDock";
import Travel from "./travel";
import Daily from "./daily";
import shoppingIllustration from "../app/assets/shopping-illustration.jpg";

export default function Home() {
  const [activeTab, setActiveTab] = useState<"Daily" | "Travel">("Daily");
  const [isGenerating, setIsGenerating] = useState(false);
  const router = useRouter();

  const handleGetOutfit = () => {
    console.log("Get Outfit (Daily)");
    // TODO: Implement actual outfit generation API call
  };

  const handleSendChat = async (message: string) => {
    // Only generate outfit if on Daily tab
    if (activeTab !== "Daily") {
      sessionStorage.setItem("userPreferences", message);
      return;
    }

    if (isGenerating) return;
    
    setIsGenerating(true);

    try {
      const today = new Date().toISOString().split('T')[0];
      const location = "Sydney, NSW, Australia";

      const requestBody: any = {
        user_id: "anonymous",
        mode: "daily",
        topn: 1,
        context: {
          location: location,
          date: today,
          mode: "daily",
          user_preferences: message,  // Use the message directly as preferences
        },
      };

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

      sessionStorage.setItem("outfitResults", JSON.stringify(data));
      router.push("/outfit_results");
    } catch (err: any) {
      console.error("Error generating outfit:", err);
      setIsGenerating(false);
      // Optionally show error message to user
      alert(`Failed to generate outfit: ${err.message || "Please try again."}`);
    }
  };

  return (
    <>
      <Head>
        <title>AIOutfit - AI-Powered Outfit Recommendations</title>
        <meta
          name="description"
          content="Get personalized outfit recommendations powered by AI"
        />
        <meta name="viewport" content="width=device-width, initial-scale=1" />
        <link rel="icon" href="/favicon.ico" />
      </Head>

      <div className="min-h-screen bg-white">
        <Header />

        {/* Side-by-side layout: Image (1) | Tabs (2) */}
        <div className="max-w-6xl mx-auto w-full py-6 grid grid-cols-1 md:grid-cols-[3fr_2fr] gap-6 items-start">
          {/* Hero Illustration (left - 1fr, absolute positioned) */}
          <div className="relative min-h-[600px]">
            <Image
              src={shoppingIllustration}
              alt="People shopping with mobile and bags"
              className="absolute left-0 top-1/2 -translate-y-1/2 max-w-full h-auto"
              priority
            />
          </div>

          {/* Tabs and content (right - 2fr) */}
          <main className="max-w-4xl mx-auto w-full">
            {/* Tab Switcher */}
            <div className="flex justify-center mb-12">
              <div className="w-full max-w-md">
                <Tabs active={activeTab} onChange={setActiveTab} />
              </div>
            </div>

            {/* Content based on active tab */}
            {activeTab === "Daily" && <Daily />}

            {activeTab === "Travel" && <Travel />}
          </main>
        </div>

        {/* Fixed Chat Dock */}
        <ChatDock onSend={handleSendChat} />
        
        {/* Loading overlay when generating */}
        {isGenerating && (
          <div className="fixed inset-0 bg-black/50 flex items-center justify-center z-50">
            <div className="bg-white rounded-lg p-6 flex flex-col items-center gap-4">
              <div className="h-8 w-8 animate-spin rounded-full border-4 border-violet-600 border-t-transparent"></div>
              <p className="text-gray-700">Generating outfit recommendations...</p>
            </div>
          </div>
        )}
      </div>
    </>
  );
}
