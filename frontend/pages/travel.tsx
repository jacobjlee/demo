import { useMemo, useState } from "react";
import Head from "next/head";
import { Box, Stack, TextField, Typography } from "@mui/material";
import { ThemeProvider, createTheme } from "@mui/material/styles";
import Autocomplete from "@mui/material/Autocomplete";
import { LocalizationProvider } from "@mui/x-date-pickers/LocalizationProvider";
import { DatePicker } from "@mui/x-date-pickers/DatePicker";
import { AdapterDayjs } from "@mui/x-date-pickers/AdapterDayjs";
import dayjs, { Dayjs } from "dayjs";
import countries from "world-countries";
import { State, City } from "country-state-city";
import { useRouter } from "next/router";

type CountryOption = {
  label: string;
  code: string; // ISO 3166-1 alpha-2
  flag: string;
};

type StateOption = {
  label: string; // State name
  code: string; // State ISO code
};
type SuburbOption = {
  label: string; // Suburb name
};

function countryCodeToFlagEmoji(countryCode: string): string {
  if (!countryCode || countryCode.length !== 2) return "";
  const base = 127397;
  const upper = countryCode.toUpperCase();
  return String.fromCodePoint(...[...upper].map((c) => base + c.charCodeAt(0)));
}

export default function Travel() {
  const router = useRouter();
  const [selectedCountry, setSelectedCountry] = useState<CountryOption | null>(
    null
  );
  const [startDate, setStartDate] = useState<Dayjs | null>(null);
  const [endDate, setEndDate] = useState<Dayjs | null>(null);
  const [selectedState, setSelectedState] = useState<StateOption | null>(null);
  const [selectedSuburb, setSelectedSuburb] = useState<string>("");
  const [isLoading, setIsLoading] = useState<boolean>(false);

  const stateOptions: StateOption[] = useMemo(() => {
    if (!selectedCountry) return [];
    const iso2 = selectedCountry.code;
    return State.getStatesOfCountry(iso2)
      .map((s) => ({ label: s.name, code: s.isoCode }))
      .sort((a, b) => a.label.localeCompare(b.label));
  }, [selectedCountry]);

  const suburbOptions: SuburbOption[] = useMemo(() => {
    if (!selectedCountry || !selectedState) return [];
    return City.getCitiesOfState(selectedCountry.code, selectedState.code)
      .map((c) => ({ label: c.name }))
      .sort((a, b) => a.label.localeCompare(b.label));
  }, [selectedCountry, selectedState]);

  const countryOptions: CountryOption[] = useMemo(() => {
    return countries
      .map((c) => ({
        label: c.name.common,
        code: c.cca2,
        flag: countryCodeToFlagEmoji(c.cca2 || ""),
      }))
      .sort((a, b) => a.label.localeCompare(b.label));
  }, []);

  const canSubmit = Boolean(
    selectedCountry && selectedState && selectedSuburb && startDate && endDate
  );

  const handleSubmit = async () => {
    if (!canSubmit || isLoading) return;
    
    setIsLoading(true);
    
    try {
      // Calculate duration in days
      const start = startDate!.toDate();
      const end = endDate!.toDate();
      const durationDays = Math.max(1, Math.ceil((end.getTime() - start.getTime()) / (1000 * 60 * 60 * 24)));
      
      // Build location string: "Suburb, State, Country"
      const location = `${selectedSuburb}, ${selectedState!.label}, ${selectedCountry!.label}`;
      
      // Use start date as the main date for recommendations
      const startDateStr = startDate!.format("YYYY-MM-DD");
      
      const requestBody: any = {
        user_id: "anonymous",
        mode: "travel",
        topn: 3, // Request 3 outfits for travel
        context: {
          location: location,
          date: startDateStr,
          mode: "travel",
          duration_days: durationDays,
          activities: [], // Can be extended later
        },
      };

      const controller = new AbortController();
      // Increased timeout to 300s (5 minutes) for travel mode with image generation
      // Image generation can take 20-90s per image, plus recommendation logic (20-60s)
      // Total: ~40-150s, so 300s provides comfortable buffer
      const timeoutId = setTimeout(() => controller.abort(), 300000); // 300s (5 min) timeout
      
      // Use relative path to go through Next.js proxy (avoids CORS issues)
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

      // Check for travel mode (weather_groups) or daily mode (results)
      const hasResults = data.results && data.results.length > 0;
      const hasWeatherGroups = data.weather_groups && data.weather_groups.length > 0;
      
      if (!hasResults && !hasWeatherGroups) {
        throw new Error("Backend returned no outfit results");
      }

      // Store original request parameters for regeneration
      sessionStorage.setItem("lastRecommendationRequest", JSON.stringify(requestBody));
      // Store results in sessionStorage for outfit_results page
      sessionStorage.setItem("outfitResults", JSON.stringify(data));
      router.push("/outfit_results");
    } catch (err: any) {
      console.error("Error fetching travel outfit recommendation:", err);
      
      let errorMessage = "Failed to generate travel outfits. Please try again.";
      
      if (err.name === "AbortError") {
        errorMessage = "Request timeout (5 minutes). Image generation and travel outfit recommendation can take 1-3 minutes. Please try again.";
      } else if (err.message) {
        errorMessage = err.message;
        // Log full error for debugging
        console.error("Full error details:", err);
      } else if (err instanceof TypeError && err.message.includes("fetch")) {
        errorMessage = "Cannot connect to backend. Please make sure the backend server is running on http://localhost:5000";
      }
      
      alert(errorMessage);
      setIsLoading(false);
    }
  };

  return (
    <div className="h-full bg-white overflow-hidden">
      <div className="max-w-md mx-auto px-4">
        <div className="text-center mb-8">
          <h1 className="text-3xl font-bold text-gray-900">Travel Outfits</h1>
          <p className="text-gray-600 mt-2">
            Select your destination and travel dates to generate outfit plans.
          </p>
        </div>

        <LocalizationProvider dateAdapter={AdapterDayjs}>
          <ThemeProvider
            theme={createTheme({
              palette: {
                primary: { main: "#7c3aed" }, // Tailwind violet-600
              },
            })}
          >
            <Box maxWidth={448} mx="auto" width="100%">
              <Stack spacing={3}>
                <Autocomplete
                  options={countryOptions}
                  autoHighlight
                  getOptionLabel={(option) => option.label}
                  onChange={(_, value) => {
                    setSelectedCountry(value);
                    setSelectedState(null);
                    setSelectedSuburb("");
                  }}
                  renderOption={(props, option) => (
                    <li {...props} key={option.code}>
                      <span style={{ marginRight: 8 }}>{option.flag}</span>
                      <span>{option.label}</span>
                    </li>
                  )}
                  renderInput={(params) => (
                    <TextField
                      {...params}
                      label="Country"
                      placeholder="Type to search countries"
                      inputProps={{
                        ...params.inputProps,
                        autoComplete: "new-password",
                      }}
                    />
                  )}
                />

                <Autocomplete
                  options={stateOptions}
                  autoHighlight
                  disabled={!selectedCountry}
                  getOptionLabel={(option) => option.label}
                  onChange={(_, value) => {
                    setSelectedState(value);
                    setSelectedSuburb("");
                  }}
                  renderInput={(params) => (
                    <TextField
                      {...params}
                      label="State"
                      placeholder={
                        selectedCountry
                          ? "Type to search states"
                          : "Select country first"
                      }
                    />
                  )}
                />

                <Autocomplete
                  options={suburbOptions}
                  autoHighlight
                  disabled={!selectedState}
                  getOptionLabel={(option) => option.label}
                  onChange={(_, value) => setSelectedSuburb(value?.label || "")}
                  renderInput={(params) => (
                    <TextField
                      {...params}
                      label="Suburb"
                      placeholder={
                        selectedState
                          ? "Type to search suburbs"
                          : "Select state first"
                      }
                    />
                  )}
                />

                <Stack direction={{ xs: "column", sm: "row" }} spacing={2}>
                  <DatePicker
                    label="Start Date"
                    value={startDate}
                    onChange={(newValue) => setStartDate(newValue)}
                    disablePast
                    format="DD/MM/YYYY"
                    slotProps={{ textField: { fullWidth: true } }}
                  />
                  <DatePicker
                    label="End Date"
                    value={endDate}
                    onChange={(newValue) => setEndDate(newValue)}
                    minDate={startDate || dayjs()}
                    disablePast
                    format="DD/MM/YYYY"
                    slotProps={{ textField: { fullWidth: true } }}
                  />
                </Stack>

                <div className="flex justify-end items-center">
                  <button
                    type="button"
                    onClick={handleSubmit}
                    disabled={!canSubmit || isLoading}
                    className="inline-flex items-center gap-2 rounded-md border border-violet-600 bg-violet-600 px-4 py-2 text-sm font-medium text-white shadow-sm hover:bg-violet-700 disabled:cursor-not-allowed disabled:opacity-70"
                  >
                    {isLoading ? "Generating" : "Generate Outfit"}
                    {isLoading && (
                      <span
                        className="h-4 w-4 animate-spin rounded-full border-2 border-white border-t-transparent"
                        aria-hidden
                      />
                    )}
                  </button>
                </div>

                {canSubmit && (
                  <Box>
                    <Typography variant="caption" color="text.secondary">
                      Selected: {selectedSuburb}, {selectedState?.label},{" "}
                      {selectedCountry?.flag} {selectedCountry?.label}
                      {" · "}
                      {startDate?.format("DD/MM/YYYY")} →{" "}
                      {endDate?.format("DD/MM/YYYY")}
                    </Typography>
                  </Box>
                )}
              </Stack>
            </Box>
          </ThemeProvider>
        </LocalizationProvider>
      </div>
    </div>
  );
}
