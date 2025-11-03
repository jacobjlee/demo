import os
import json
from typing import List, Tuple, Dict, Any

from app.services.reco.rag_index import get_catalog_retriever
from app.services.reco.agents.types import RecoContext, CandidateItem, CandidateOutfit, Weather, Violation
from app.services.reco.agents.forecast import ForecastReasoningAgent
from app.services.reco.agents.constraints import ConstraintCheckerAgent
from app.services.reco.agents.packing import PackingOptimizerAgent
from app.services.reco.policy import get_policy_for_mode
from app.models.reco import StylePreference
from app.extensions import db


def _to_candidate_outfit(items: List[dict]) -> CandidateOutfit:
    """Convert dict items to CandidateOutfit."""
    return CandidateOutfit(
        items=[
            CandidateItem(
                name=i["name"],
                category=i["category"],
                color=i.get("color"),
                price=float(i["price"]),
            )
            for i in items
        ],
        price=float(sum(float(i["price"]) for i in items)),
    )


def _format_items_for_llm(items: List[dict]) -> str:
    """Format items list as JSON string for LLM consumption."""
    return json.dumps(items, indent=2)


class ControllerAgent:
    """Agent that uses LangChain tools for outfit recommendations.
    Receives context, calls tools (RAG, weather, constraints), and generates outfits.
    """

    def __init__(self):
        self._debug_on = os.getenv("AGENT_DEBUG", "false").lower() in {"1", "true", "yes"}
        self.retriever = get_catalog_retriever()
        self._weather_agent = ForecastReasoningAgent()
        self._constraint_agent = ConstraintCheckerAgent()
        self._packing_agent = PackingOptimizerAgent()
        
        # Initialize LLM with OpenAI
        self._llm = None
        self._llm_with_tools = None
        try:
            if os.getenv("OPENAI_API_KEY"):
                from langchain_openai import ChatOpenAI
                self._llm = ChatOpenAI(
                    model=os.getenv("LLM_MODEL", "gpt-4o-mini"), 
                    temperature=0
                )
                if self._debug_on:
                    print("[AGENT] Using OpenAI:", os.getenv("LLM_MODEL", "gpt-4o-mini"))
                
                # Bind tools to LLM
                from langchain_core.tools import tool
                tools = [
                    self._create_retrieve_items_tool(),
                    self._create_get_weather_tool(),
                    self._create_check_constraints_tool(),
                ]
                self._llm_with_tools = self._llm.bind_tools(tools, parallel_tool_calls=False)
                if self._debug_on:
                    print(f"[AGENT] Bound {len(tools)} tools to LLM")
        except Exception as e:
            self._llm = None
            self._llm_with_tools = None
            if self._debug_on:
                print(f"[AGENT] Failed to initialize LLM: {e}; will use heuristic generation.")

    def _create_retrieve_items_tool(self):
        """Create tool for retrieving items from catalog."""
        from langchain_core.tools import tool
        retriever = self.retriever
        debug_on = self._debug_on
        
        @tool
        def retrieve_items(query: str) -> str:
            """Retrieve fashion items from catalog based on query.
            
            Args:
                query: Search query (e.g., 'daily casual top', 'budget<=100')
            
            Returns:
                JSON string of items list with sku, name, category, color, price
            """
            items = retriever.invoke(query)
            if debug_on:
                print(f"[TOOL retrieve_items] query='{query}', found {len(items)} items")
            return _format_items_for_llm(items)
        
        return retrieve_items

    def _create_get_weather_tool(self):
        """Create tool for getting weather information."""
        from langchain_core.tools import tool
        weather_agent = self._weather_agent
        debug_on = self._debug_on
        
        @tool
        def get_weather(location: str, date: str) -> str:
            """Get weather forecast for a location and date.
            
            Args:
                location: Location string (e.g., 'Sydney')
                date: Date string (e.g., '2024-01-15')
            
            Returns:
                JSON string with temp_min, temp_max, rain_prob, wind
            """
            ctx = RecoContext(location=location, date=date)
            weather = weather_agent.get_weather(ctx)
            result = {
                "temp_min": weather.temp_min,
                "temp_max": weather.temp_max,
                "rain_prob": weather.rain_prob,
                "wind": weather.wind
            }
            if debug_on:
                print(f"[TOOL get_weather] {location} {date}: {result}")
            return json.dumps(result)
        
        return get_weather

    def _create_check_constraints_tool(self):
        """Create tool for checking outfit constraints."""
        from langchain_core.tools import tool
        constraint_agent = self._constraint_agent
        debug_on = self._debug_on
        
        @tool
        def check_constraints(
            outfit_items_json: str,
            weather_json: str,
            budget: float = None,
            mode: str = "daily"
        ) -> str:
            """Check if an outfit meets constraints and preferences.
            
            Args:
                outfit_items_json: JSON string of outfit items
                weather_json: JSON string of weather info
                budget: Optional budget limit
                mode: Mode (daily/travel/blogger)
            
            Returns:
                JSON string with 'valid' (bool) and 'violations' (list)
            """
            try:
                items = json.loads(outfit_items_json)
                weather_data = json.loads(weather_json)
                
                outfit = _to_candidate_outfit(items)
                weather = Weather(
                    temp_min=weather_data["temp_min"],
                    temp_max=weather_data["temp_max"],
                    rain_prob=weather_data["rain_prob"],
                    wind=weather_data["wind"]
                )
                
                ctx = RecoContext(location="", date="", mode=mode, budget=budget)
                pref = None  # Will be set from user_id in recommend()
                policy = get_policy_for_mode(mode)
                
                ok, violations = constraint_agent.check(outfit, weather, pref, ctx, policy)
                
                result = {
                    "valid": ok,
                    "violations": [{"code": v.code, "message": v.message} for v in violations]
                }
                if debug_on:
                    print(f"[TOOL check_constraints] valid={ok}, violations={len(violations)}")
                return json.dumps(result)
            except Exception as e:
                if debug_on:
                    print(f"[TOOL check_constraints] Error: {e}")
                return json.dumps({"valid": False, "violations": [{"code": "ERROR", "message": str(e)}]})
        
        return check_constraints

    def _execute_tools(self, tool_calls: List[Any], user_id: str = None) -> List[Any]:
        """Execute tool calls and return results."""
        from langchain_core.messages import ToolMessage
        
        tool_map = {
            tool.name: tool for tool in [
                self._create_retrieve_items_tool(),
                self._create_get_weather_tool_with_user(user_id),
                self._create_check_constraints_tool(),
            ]
        }
        
        results = []
        for tool_call in tool_calls:
            tool_name = tool_call.get("name") if isinstance(tool_call, dict) else getattr(tool_call, "name", None)
            tool_args = tool_call.get("args") if isinstance(tool_call, dict) else getattr(tool_call, "args", {})
            tool_id = tool_call.get("id") if isinstance(tool_call, dict) else getattr(tool_call, "id", None)
            
            if tool_name in tool_map:
                try:
                    tool = tool_map[tool_name]
                    result = tool.invoke(tool_args)
                    results.append(ToolMessage(content=result, tool_call_id=tool_id))
                    if self._debug_on:
                        print(f"[AGENT] Executed tool '{tool_name}'")
                except Exception as e:
                    error_msg = f"Error executing {tool_name}: {str(e)}"
                    results.append(ToolMessage(content=error_msg, tool_call_id=tool_id))
                    if self._debug_on:
                        print(f"[AGENT] Tool error: {error_msg}")
            else:
                error_msg = f"Unknown tool: {tool_name}"
                results.append(ToolMessage(content=error_msg, tool_call_id=tool_id))
        
        return results

    def _retrieve_items(self, ctx: RecoContext) -> List[dict]:
        # If virtual items are enabled, skip catalog retrieval entirely
        if os.getenv("AGENT_VIRTUAL_ITEMS", "false").lower() in {"1", "true", "yes"}:
            if self._debug_on:
                print("[AGENT] Virtual items mode enabled; skipping catalog retrieval")
            return []
        query_parts = [ctx.mode or "daily"]
        if ctx.activities:
            query_parts += ctx.activities
        if ctx.budget is not None:
            query_parts.append(f"budget<= {ctx.budget}")
        q = " ".join(query_parts)
        items = self.retriever.invoke(q)
        if self._debug_on:
            print(f"[AGENT] RAG query='{q}', retrieved={len(items)} items")
        return items

    def _pick_outfits_with_llm(self, ctx: RecoContext, pool: List[dict], k: int) -> List[CandidateOutfit]:
        if not self._llm or not pool:
            # If virtual mode allows creating items from scratch, still try LLM
            if self._llm and os.getenv("AGENT_VIRTUAL_ITEMS", "false").lower() in {"1", "true", "yes"}:
                try:
                    from langchain_core.prompts import ChatPromptTemplate
                    prompt = ChatPromptTemplate.from_template(
                        """
You are a fashion assistant. Build {k} diverse outfits for the user FROM SCRATCH (no catalog).
Context:
- mode: {mode}
- activities: {activities}
- budget: {budget}
- weather hint: temp_min may be <15 in cold seasons

Rules:
- Each outfit 2-4 items; include at least one top and one bottom-like item (category contains 'top' or 'pant/jean/skirt/trouser').
- Ensure realistic fields: name, category, color, and price within budget if provided.
- Return STRICT JSON: {"outfits":[{"items":[{"name":"...","category":"...","color":"...","price":0.0}],"price":0.0}]}
"""
                    )
                    chain = prompt | self._llm
                    res = chain.invoke(
                        {"k": k, "mode": ctx.mode, "activities": ctx.activities, "budget": ctx.budget}
                    )
                    import json

                    data = json.loads(res.content)
                    outs = []
                    for o in data.get("outfits", [])[:k]:
                        # synthesize sku to avoid None
                        for idx, it in enumerate(o.get("items", [])):
                            it.setdefault("sku", f"VIRT-{idx}")
                        outs.append(_to_candidate_outfit(o["items"]))
                    if self._debug_on:
                        print(f"[AGENT] LLM built {len(outs)} virtual outfits")
                    return outs
                except Exception:
                    if self._debug_on:
                        print("[AGENT] LLM virtual build failed; will fallback.")
                    return []
            return []
        try:
            from langchain_core.prompts import ChatPromptTemplate
            prompt = ChatPromptTemplate.from_template(
                """
You are a fashion assistant. Build {k} diverse outfits for the user.
Context:
- mode: {mode}
- activities: {activities}
- budget: {budget}

Candidate items (JSON list): {pool}

Rules:
- Each outfit 2-4 items and must include at least one top and one bottom-like item (category contains 'top' or 'pant/jean/skirt/trouser').
- Stay within budget if provided.
- Return STRICT JSON: {{"outfits":[{{"items":[{{"sku":"...","name":"...","category":"...","color":"...","price": 0.0}}],"price": 0.0}}]}}
"""
            )
            chain = prompt | self._llm
            res = chain.invoke(
                {
                    "k": k,
                    "mode": ctx.mode,
                    "activities": ctx.activities,
                    "budget": ctx.budget,
                    "pool": pool,
                }
            )
            import json

            data = json.loads(res.content)
            outs = []
            for o in data.get("outfits", [])[:k]:
                outs.append(_to_candidate_outfit(o["items"]))
            if self._debug_on:
                print(f"[AGENT] LLM built {len(outs)} outfits from pool={len(pool)}")
            return outs
        except Exception:
            if self._debug_on:
                print("[AGENT] LLM outfit build failed; falling back to heuristic.")
            return []

    def _create_get_weather_tool_with_user(self, user_id: str = None):
        """Create weather tool with user_id for cache validation."""
        from langchain_core.tools import tool
        weather_agent = self._weather_agent
        debug_on = self._debug_on
        
        @tool
        def get_weather(location: str, date: str) -> str:
            """Get weather forecast for a location and date.
            
            Args:
                location: Location string (e.g., 'Sydney')
                date: Date string (e.g., '2024-01-15')
            
            Returns:
                JSON string with temp_min, temp_max, rain_prob, wind
            """
            ctx = RecoContext(location=location, date=date)
            weather = weather_agent.get_weather(ctx, user_id)
            result = {
                "temp_min": weather.temp_min,
                "temp_max": weather.temp_max,
                "rain_prob": weather.rain_prob,
                "wind": weather.wind
            }
            if debug_on:
                print(f"[TOOL get_weather] {location} {date}: {result}")
            return json.dumps(result)
        
        return get_weather
    
    def _generate_outfits_with_tools(self, ctx: RecoContext, topn: int, user_id: str = None) -> Tuple[List[CandidateOutfit], Weather]:
        """Generate outfits using LLM with tool calling loop."""
        if not self._llm:
            # Fallback to non-tool approach
            return self._generate_outfits_heuristic(ctx, topn, user_id)
        
        # Re-create tools with user_id for this request
        from langchain_core.tools import tool
        tools = [
            self._create_retrieve_items_tool(),
            self._create_get_weather_tool_with_user(user_id),
            self._create_check_constraints_tool(),
        ]
        llm_with_tools = self._llm.bind_tools(tools, parallel_tool_calls=False)
        
        # Check if virtual items mode is enabled
        virtual_mode = os.getenv("AGENT_VIRTUAL_ITEMS", "false").lower() in {"1", "true", "yes"}
        
        # If virtual mode, directly generate outfits from scratch (skip retrieval)
        if virtual_mode:
            return self._generate_virtual_outfits_direct(ctx, topn, user_id)
        
        from langchain_core.messages import HumanMessage, SystemMessage
        
        # Build system prompt
        system_prompt = """You are a fashion recommendation assistant. 
Your task is to help users find the best outfits based on their context.

You have access to these tools:
1. retrieve_items: Search the fashion catalog
2. get_weather: Get weather forecast for planning
3. check_constraints: Validate if an outfit meets requirements

Steps:
1. First, get the weather for the location and date
2. Retrieve relevant items from the catalog
3. Build {topn} diverse outfits (2-4 items each, must include top + bottom)
4. Check constraints for each outfit
5. Return final valid outfits as JSON

Each outfit must include:
- At least one top (shirt, tee, top, etc.)
- At least one bottom (pants, jeans, skirt, trousers, etc.)
- Optional: shoes, outerwear (if cold weather)

Return your final answer as JSON:
{{"outfits": [{{"items": [{{"sku": "...", "name": "...", "category": "...", "color": "...", "price": 0.0}}], "price": 0.0}}]}}""".format(topn=topn)
        
        user_prompt = f"""Generate {topn} outfits for:
- Mode: {ctx.mode}
- Location: {ctx.location}
- Date: {ctx.date}
- Activities: {', '.join(ctx.activities) if ctx.activities else 'general'}
- Budget: {ctx.budget if ctx.budget else 'no limit'}
{'- User preferences: ' + ctx.user_preferences if ctx.user_preferences else ''}
"""
        
        messages = [SystemMessage(content=system_prompt), HumanMessage(content=user_prompt)]
        max_iterations = 10
        iteration = 0
        retrieve_items_called = False
        
        while iteration < max_iterations:
            iteration += 1
            if self._debug_on:
                print(f"[AGENT] Tool loop iteration {iteration}")
            
            # Call LLM with tools (using dynamically created tools with user_id)
            response = llm_with_tools.invoke(messages)
            messages.append(response)
            
            # Check if LLM wants to call tools
            if hasattr(response, 'tool_calls') and response.tool_calls:
                if self._debug_on:
                    print(f"[AGENT] LLM wants to call {len(response.tool_calls)} tool(s)")
                
                # Check if retrieve_items is being called
                for tool_call in response.tool_calls:
                    tool_name = tool_call.get("name") if isinstance(tool_call, dict) else getattr(tool_call, "name", None)
                    if tool_name == "retrieve_items":
                        retrieve_items_called = True
                
                # Execute tools
                tool_results = self._execute_tools(response.tool_calls, user_id)
                
                # If retrieve_items returned empty (catalog is empty), switch to virtual generation
                if retrieve_items_called and len(tool_results) > 0:
                    for tool_result in tool_results:
                        if hasattr(tool_result, 'content'):
                            try:
                                # Check if result is empty array
                                import json
                                content_data = json.loads(tool_result.content)
                                if isinstance(content_data, list) and len(content_data) == 0:
                                    if self._debug_on:
                                        print("[AGENT] Catalog is empty, switching to virtual outfit generation")
                                    # Switch to direct virtual generation
                                    return self._generate_virtual_outfits_direct(ctx, topn, user_id)
                            except (json.JSONDecodeError, TypeError):
                                pass
                
                messages.extend(tool_results)
                continue
            
            # LLM returned final answer
            try:
                content = response.content
                # Try to parse JSON from response
                if "{" in content and "outfits" in content:
                    # Extract JSON from markdown code blocks if present
                    import re
                    json_match = re.search(r'\{.*"outfits".*\}', content, re.DOTALL)
                    if json_match:
                        data = json.loads(json_match.group())
                    else:
                        data = json.loads(content)
                    
                    outfits = []
                    for o in data.get("outfits", [])[:topn]:
                        outfits.append(_to_candidate_outfit(o["items"]))
                    
                    # Get weather for return value
                    weather_ctx = RecoContext(location=ctx.location, date=ctx.date)
                    weather = self._weather_agent.get_weather(weather_ctx, user_id)
                    
                    if self._debug_on:
                        print(f"[AGENT] Generated {len(outfits)} outfits via tool loop")
                    return outfits, weather
            except Exception as e:
                if self._debug_on:
                    print(f"[AGENT] Failed to parse LLM response: {e}")
                break
        
        # Fallback if tool loop didn't work
        if self._debug_on:
            print("[AGENT] Tool loop failed, falling back to heuristic")
        return self._generate_outfits_heuristic(ctx, topn, user_id)

    def _generate_virtual_outfits_direct(self, ctx: RecoContext, topn: int, user_id: str = None) -> Tuple[List[CandidateOutfit], Weather]:
        """Directly generate virtual outfits from scratch using LLM (no catalog retrieval)."""
        if not self._llm:
            # Fallback to heuristic
            return self._generate_outfits_heuristic(ctx, topn, user_id)
        
        from langchain_core.messages import HumanMessage, SystemMessage
        
        # Get weather first
        weather = self._weather_agent.get_weather(ctx, user_id)
        
        system_prompt = """You are a fashion recommendation assistant. 
Generate diverse outfits FROM SCRATCH (creating virtual items).

Rules:
- Each outfit must have 2-4 items
- Must include at least one top (shirt, tee, top, etc.)
- Must include at least one bottom (pants, jeans, skirt, trousers, etc.)
- Optional: shoes, outerwear (especially if cold weather, temp_min < 15)
- Ensure realistic names, categories, colors, and prices
- Stay within budget if provided
- Use SKU format: "VIRT-{category}-{number}" (e.g., "VIRT-TOP-1", "VIRT-PANT-1")

Return STRICT JSON format:
{"outfits": [{"items": [{"sku": "...", "name": "...", "category": "...", "color": "...", "price": 0.0}], "price": 0.0}]}"""
        
        user_prompt = f"""Generate {topn} diverse outfits from scratch:

Context:
- Mode: {ctx.mode}
- Location: {ctx.location}
- Date: {ctx.date}
- Activities: {', '.join(ctx.activities) if ctx.activities else 'general'}
- Budget: {ctx.budget if ctx.budget else 'no limit'}
- Weather: temp_min={weather.temp_min}°C, temp_max={weather.temp_max}°C, rain_prob={weather.rain_prob*100}%
{f'- User preferences: {ctx.user_preferences}' if ctx.user_preferences else ''}

Generate {topn} outfits that fit this context. Each outfit should be realistic and appropriate.
{f'Please consider the user preferences: {ctx.user_preferences}' if ctx.user_preferences else ''}
Return ONLY the JSON, no other text.
"""
        
        try:
            messages = [SystemMessage(content=system_prompt), HumanMessage(content=user_prompt)]
            res = self._llm.invoke(messages)
            
            # Parse response
            content = res.content if hasattr(res, 'content') else str(res)
            import re
            json_match = re.search(r'\{.*"outfits".*\}', content, re.DOTALL)
            if json_match:
                data = json.loads(json_match.group())
            else:
                data = json.loads(content)
            
            outfits = []
            for o_idx, o in enumerate(data.get("outfits", [])[:topn]):
                # Ensure SKU exists for virtual items
                print(f"[AGENT] Processing outfit {o_idx+1}: {len(o.get('items', []))} items")
                for idx, it in enumerate(o.get("items", [])):
                    if not it.get("sku"):
                        it["sku"] = f"VIRT-{it.get('category', 'ITEM').upper().replace(' ', '-')}-{idx+1}"
                    # Log item details for debugging
                    print(f"[AGENT]   Item {idx+1}: name='{it.get('name')}', category='{it.get('category')}', color='{it.get('color')}'")
                outfits.append(_to_candidate_outfit(o["items"]))
            
            print(f"[AGENT] Generated {len(outfits)} virtual outfits directly from LLM")
            return outfits, weather
        except Exception as e:
            if self._debug_on:
                print(f"[AGENT] Virtual outfit generation failed: {e}, falling back to heuristic")
            return self._generate_outfits_heuristic(ctx, topn, user_id)

    def _generate_outfits_heuristic(self, ctx: RecoContext, topn: int, user_id: str = None) -> Tuple[List[CandidateOutfit], Weather]:
        """Fallback heuristic outfit generation."""
        weather = self._weather_agent.get_weather(ctx, user_id)
        pool = self._retrieve_items(ctx)
        
        if os.getenv("AGENT_VIRTUAL_ITEMS", "false").lower() in {"1", "true", "yes"} and not pool:
            pool = [
                {"sku": "V-T1", "name": "Virtual Tee", "category": "top", "color": "white", "price": 19.9},
                {"sku": "V-P1", "name": "Virtual Pants", "category": "pants", "color": "black", "price": 39.9},
                {"sku": "V-S1", "name": "Virtual Shoes", "category": "shoes", "color": "white", "price": 49.9},
                {"sku": "V-O1", "name": "Virtual Jacket", "category": "outer", "color": "blue", "price": 59.9},
            ]
            if self._debug_on:
                print(f"[AGENT] Created {len(pool)} virtual items")
        
        tops = [x for x in pool if (x.get("category") or "").lower().find("top") >= 0]
        bottoms = [x for x in pool if any(k in (x.get("category") or "").lower() for k in ("pant", "jean", "skirt", "trouser"))]
        shoes = [x for x in pool if (x.get("category") or "").lower().find("shoe") >= 0]
        outers = [x for x in pool if any(k in (x.get("category") or "").lower() for k in ("coat", "outer", "jacket", "hoodie"))]
        
        if self._debug_on:
            print(f"[AGENT] Heuristic pools: tops={len(tops)} bottoms={len(bottoms)} shoes={len(shoes)} outers={len(outers)}")
        
        outfits = []
        if not tops or not bottoms:
            if self._debug_on:
                print(f"[AGENT] Cannot generate outfits: missing tops ({len(tops)}) or bottoms ({len(bottoms)})")
            return [], weather
        
        for i, t in enumerate(tops[:8]):
            if i >= topn * 3:
                break
            if not bottoms:
                break
            b = bottoms[i % len(bottoms)]
            combo = [t, b]
            if shoes:
                combo.append(shoes[i % len(shoes)])
            if outers and weather.temp_min < 15:
                combo.append(outers[i % len(outers)])
            outfits.append(_to_candidate_outfit(combo))
        
        if self._debug_on:
            print(f"[AGENT] Heuristic built {len(outfits)} outfits")
        
        return outfits, weather

    def recommend(self, user_id: str, ctx: RecoContext, topn: int) -> Tuple[List[CandidateOutfit], list, object, list]:
        """Main recommendation method using tool-based approach.
        
        Workflow:
        1. Generate outfits using LLM with tools (retrieve_items, get_weather, check_constraints)
        2. Apply final constraint filtering and scoring
        3. Return top N results with diagnostics
        
        Args:
            user_id: User ID for personalized recommendations and cache validation
            ctx: Recommendation context
            topn: Number of results to return
        """
        """Main recommendation method using tool-based approach.
        
        Workflow:
        1. Generate outfits using LLM with tools (retrieve_items, get_weather, check_constraints)
        2. Apply final constraint filtering and scoring
        3. Return top N results with diagnostics
        """
        print("[AGENT] ========== Starting Agent recommend() ==========")
        print(f"[AGENT] user_id={user_id}, ctx.mode={ctx.mode}, topn={topn}")
        
        pref = StylePreference.query.filter_by(user_id=user_id).first() if user_id else None
        policy = get_policy_for_mode(ctx.mode or "daily")
        print(f"[AGENT] User preferences: {'found' if pref else 'none'}, policy budget_weight={policy.budget_weight}")

        # Generate outfits using tools (or fallback to heuristic)
        # Generate a bit more than topn to account for constraint filtering, but cap at 3 max
        generate_count = min(topn + 1, 3)  # Generate topn+1, but max 3 outfits
        print(f"[AGENT] Step 1: Generating outfits (requesting {generate_count} outfits, will return top {topn})...")
        outfits, weather = self._generate_outfits_with_tools(ctx, generate_count, user_id)
        print(f"[AGENT] Generated {len(outfits)} outfits, weather: temp_min={weather.temp_min}, temp_max={weather.temp_max}")
        
        if len(outfits) == 0:
            print("[AGENT] ❌ ERROR: No outfits generated!")
            return [], [], weather, []
        
        # Final constraint checking and scoring (LLM may have already checked, but we verify)
        print(f"[AGENT] Step 2: Checking constraints for {len(outfits)} outfits...")
        ranked = []
        diags = {}
        failed_count = 0
        
        for idx, c in enumerate(outfits):
            ok, violations = self._constraint_agent.check(c, weather, pref, ctx, policy)
            if not ok:
                failed_count += 1
                if idx < 3:  # Log first 3 failures for debugging
                    violation_msgs = [v.message if hasattr(v, 'message') else str(v) for v in violations[:2]]
                    print(f"[AGENT]   Outfit {idx+1} FAILED constraints: {len(violations)} violations - {violation_msgs}")
                continue
            
            if idx < 3:  # Only log first 3 for debugging
                print(f"[AGENT]   Outfit {idx+1} PASSED constraints")
            
            # Score based on budget fit
            score = 50.0
            if ctx.budget is not None:
                try:
                    delta = abs(float(c.price) - float(ctx.budget))
                    score += policy.budget_weight * max(0.0, 30.0 - min(delta, 30.0))
                except Exception:
                    pass
            
            ranked.append((score, c))
            diags[frozenset((getattr(x, "sku", None), x.name, x.category) for x in c.items)] = {
                "score": score,
                "violations": [v.__dict__ for v in violations],
            }

        print(f"[AGENT] Step 3: Scoring and ranking...")
        print(f"[AGENT]   {len(ranked)} outfits passed constraints out of {len(outfits)}")
        print(f"[AGENT]   {failed_count} outfits failed constraints")
        
        # Sort and take top N
        ranked.sort(key=lambda x: x[0], reverse=True)
        results = [c for _, c in ranked][:topn]
        
        print(f"[AGENT] Step 4: Final results: {len(ranked)} passed, returning top {len(results)}")
        if len(results) == 0:
            print("[AGENT] ⚠️ WARNING: All outfits failed constraint checks!")
            print("[AGENT] This could be due to:")
            print("[AGENT]   1. Too strict constraint policies")
            print("[AGENT]   2. Outfit prices outside budget range")
            print("[AGENT]   3. Weather/temperature constraints")
        else:
            for idx, (score, outfit) in enumerate(ranked[:min(3, len(ranked))], 1):
                items_desc = ", ".join([f"{i.name} ({i.category})" for i in outfit.items[:3]])
                print(f"[AGENT]   Result {idx}: score={score:.1f}, price=${outfit.price:.2f}, items={items_desc}")

        # Packing optimization for travel mode
        if ctx.mode == "travel" and results:
            print(f"[PACKING] 🧳 Packing Agent called: mode=travel, {len(results)} outfits")
            packing = self._packing_agent.build(results, ctx, weather, user_id)
            print(f"[AGENT] Packing Agent completed: {len(packing)} items in packing list")
        else:
            packing = []
            if ctx.mode != "travel":
                print(f"[PACKING] ⏭️  Packing Agent SKIPPED: mode={ctx.mode} (only runs in 'travel' mode)")
            elif not results:
                print(f"[PACKING] ⏭️  Packing Agent SKIPPED: no outfits to pack")

        # Generate diagnostics/explanations
        diagnostics = []
        for c in results:
            key = frozenset((getattr(x, "sku", None), x.name, x.category) for x in c.items)
            d = diags.get(key, {"score": 0.0, "violations": []})
            if d["violations"]:
                msgs = [v.get("message", v.get("code", "")) for v in d["violations"]][:2]
                d["explanation"] = "; ".join(msgs)
            else:
                d["explanation"] = "Fits policies and context"
            diagnostics.append(d)
        
        if self._debug_on and diagnostics:
            top_scores = [d.get("score", 0) for d in diagnostics]
            print(f"[AGENT] Diagnostics scores={top_scores}")

        return results, packing, weather, diagnostics


controller = ControllerAgent()


