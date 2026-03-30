"""
Narrative Generator Module
Generates chart-anchored narratives using LLM with grounding checks
"""

import os
from typing import Dict, Any, Optional, List
import re


class NarrativeGenerator:
    """Generates narratives for data visualizations with grounding checks"""

    SYSTEM_PROMPT = """You are a data analyst assistant that creates clear, concise narratives for data visualizations.

Your task is to write a short paragraph (3-5 sentences) that describes what the chart shows. Focus on:
1. The main trend or pattern visible in the data
2. Notable peaks, dips, or outliers
3. Relevant comparisons (if applicable)
4. A brief insight or takeaway

Rules:
- Only make claims that can be verified from the provided statistics
- Use specific numbers from the data when relevant
- Keep the tone professional but accessible
- Do not speculate beyond what the data shows
- Avoid starting sentences with "This chart shows" - be more engaging

Format your response as a single paragraph."""

    REFINEMENT_PROMPTS = {
        "compare": "Focus on comparing different values or time periods in the data.",
        "outliers": "Highlight any outliers, unusual values, or anomalies visible in the data.",
        "trends": "Emphasize the overall trends and patterns in the data over time.",
        "summary": "Provide a high-level summary of what the visualization reveals.",
        "detailed": "Include more specific numbers and detailed observations.",
        "simple": "Simplify the narrative for a general audience.",
        "neutral": "Keep the tone neutral and avoid any interpretive language.",
        "insights": "Focus on actionable insights and implications of the data.",
    }

    def __init__(self, api_key: Optional[str] = None, provider: str = "openai"):
        self.provider = provider
        self.api_key = api_key or os.getenv("OPENAI_API_KEY") or os.getenv("ANTHROPIC_API_KEY")
        self.client = None
        self._initialize_client()

    def _initialize_client(self) -> None:
        """Initialize the LLM client"""
        if not self.api_key:
            return

        try:
            if self.provider == "openai":
                from openai import OpenAI
                self.client = OpenAI(api_key=self.api_key)
            elif self.provider == "anthropic":
                import anthropic
                self.client = anthropic.Anthropic(api_key=self.api_key)
        except Exception as e:
            print(f"Could not initialize LLM client: {e}")
            self.client = None

    def _pretty_label(self, name: str) -> str:
        """Convert raw column names into more readable labels."""
        if not name:
            return "value"

        label = name.replace("_", " ").strip()

        replacements = {
            "gdp usd bn": "GDP (USD billions)",
            "gdp growth pct": "GDP growth (%)",
            "gdp per capita usd": "GDP per capita (USD)",
            "inflation cpi pct": "Inflation (%)",
            "unemployment pct": "Unemployment (%)",
            "population mn": "Population (millions)",
            "fdi inflows usd bn": "FDI inflows (USD billions)",
            "exports usd bn": "Exports (USD billions)",
            "imports usd bn": "Imports (USD billions)",
            "trade balance usd bn": "Trade balance (USD billions)",
            "forex reserves usd bn": "Forex reserves (USD billions)",
            "policy rate pct": "Policy rate (%)",
            "pkr per usd": "PKR per USD",
            "public debt gdp pct": "Public debt to GDP (%)",
            "current account usd bn": "Current account (USD billions)",
            "literacy rate pct": "Literacy rate (%)",
            "agriculture gdp pct": "Agriculture share of GDP (%)",
            "services gdp pct": "Services share of GDP (%)",
            "industry gdp pct": "Industry share of GDP (%)",
            "tax revenue gdp pct": "Tax revenue to GDP (%)",
            "mobile per 100": "Mobile subscriptions per 100 people",
            "remittances gdp pct": "Remittances to GDP (%)",
            "exports gdp pct": "Exports to GDP (%)",
            "imports gdp pct": "Imports to GDP (%)",
            "fdi gdp pct": "FDI to GDP (%)",
            "gdp growth category": "GDP growth category",
            "inflation category": "Inflation category",
            "key events": "key events",
            "year": "year",
            "decade": "decade",
        }

        lowered = label.lower()
        if lowered in replacements:
            return replacements[lowered]

        return label.title()

    def generate_narrative(
        self,
        chart_type: str,
        columns: Dict[str, str],
        stats: Dict[str, Any],
        title: Optional[str] = None,
        refinement: Optional[str] = None,
        custom_prompt: Optional[str] = None,
    ) -> Dict[str, Any]:
        """Generate a narrative for a chart."""
        context = self._build_context(chart_type, columns, stats, title)
        prompt = self._build_prompt(context, refinement, custom_prompt)

        if self.client:
            narrative = self._generate_with_llm(prompt)
        else:
            narrative = self._generate_fallback(chart_type, columns, stats, title)

        grounding_result = self._check_grounding(narrative, stats)

        return {
            "narrative": narrative,
            "grounding": grounding_result,
            "chart_type": chart_type,
            "columns": columns,
            "refinement_applied": refinement,
        }

    def _build_context(
        self,
        chart_type: str,
        columns: Dict[str, str],
        stats: Dict[str, Any],
        title: Optional[str]
    ) -> str:
        """Build context string for the LLM"""
        context_parts = []

        context_parts.append(f"Chart Type: {chart_type.replace('_', ' ').title()}")

        if title:
            context_parts.append(f"Chart Title: {title}")

        pretty_columns = [self._pretty_label(col) for col in columns.values()]
        context_parts.append(f"Columns Used: {', '.join(pretty_columns)}")

        context_parts.append("\nStatistics:")
        for col, col_stats in stats.items():
            if isinstance(col_stats, dict):
                stats_str = ", ".join(
                    f"{k}: {v}" for k, v in col_stats.items() if v is not None
                )
                context_parts.append(f"  {self._pretty_label(col)}: {stats_str}")

        return "\n".join(context_parts)

    def _build_prompt(
        self,
        context: str,
        refinement: Optional[str],
        custom_prompt: Optional[str]
    ) -> str:
        """Build the final prompt"""
        parts = [context]

        if refinement and refinement in self.REFINEMENT_PROMPTS:
            parts.append(f"\nFocus: {self.REFINEMENT_PROMPTS[refinement]}")

        if custom_prompt:
            parts.append(f"\nUser instruction: {custom_prompt}")

        parts.append("\nWrite a clear, engaging narrative paragraph about this visualization:")

        return "\n".join(parts)

    def _generate_with_llm(self, prompt: str) -> str:
        """Generate narrative using LLM"""
        try:
            if self.provider == "openai":
                response = self.client.chat.completions.create(
                    model="gpt-3.5-turbo",
                    messages=[
                        {"role": "system", "content": self.SYSTEM_PROMPT},
                        {"role": "user", "content": prompt}
                    ],
                    max_tokens=300,
                    temperature=0.7,
                )
                return response.choices[0].message.content.strip()

            if self.provider == "anthropic":
                response = self.client.messages.create(
                    model="claude-3-haiku-20240307",
                    max_tokens=300,
                    system=self.SYSTEM_PROMPT,
                    messages=[{"role": "user", "content": prompt}]
                )
                return response.content[0].text.strip()

        except Exception as e:
            print(f"LLM generation failed: {e}")
            return self._generate_fallback_from_context(prompt)

        return self._generate_fallback_from_context(prompt)

    def _generate_fallback(
        self,
        chart_type: str,
        columns: Dict[str, str],
        stats: Dict[str, Any],
        title: Optional[str]
    ) -> str:
        """Generate a template-based narrative when LLM is unavailable"""
        narratives = {
            "histogram": self._histogram_narrative,
            "bar_chart": self._bar_chart_narrative,
            "bar_chart_aggregated": self._bar_chart_agg_narrative,
            "line_chart": self._line_chart_narrative,
            "line_chart_multi": self._line_chart_narrative,
            "scatter": self._scatter_narrative,
            "scatter_colored": self._scatter_narrative,
        }

        generator = narratives.get(chart_type, self._generic_narrative)
        return generator(columns, stats, title)

    def _histogram_narrative(self, columns: Dict[str, str], stats: Dict[str, Any], title: Optional[str]) -> str:
        """Generate improved histogram narrative"""
        x_col = columns.get("x", "value")
        x_label = self._pretty_label(x_col)
        x_stats = stats.get(x_col, {})

        parts = [f"This histogram shows how {x_label.lower()} is distributed across the dataset."]

        if "mean" in x_stats and "median" in x_stats:
            mean = x_stats["mean"]
            median = x_stats["median"]
            parts.append(f"The average is {mean:.2f}, while the median is {median:.2f}.")

            if mean > median * 1.1:
                parts.append("The distribution appears slightly right-skewed, suggesting some higher values.")
            elif mean < median * 0.9:
                parts.append("The distribution appears slightly left-skewed, suggesting some lower values.")
            else:
                parts.append("The distribution appears relatively balanced around the center.")

        if "min" in x_stats and "max" in x_stats:
            parts.append(f"Values span from {x_stats['min']:.2f} to {x_stats['max']:.2f}.")

        return " ".join(parts)

    def _bar_chart_narrative(self, columns: Dict[str, str], stats: Dict[str, Any], title: Optional[str]) -> str:
        """Generate improved bar chart narrative"""
        x_col = columns.get("x", "category")
        x_label = self._pretty_label(x_col)
        x_stats = stats.get(x_col, {})

        parts = [f"This bar chart compares counts across different {x_label.lower()} groups."]

        if "unique_count" in x_stats:
            parts.append(f"There are {x_stats['unique_count']} distinct categories represented.")

        if "most_common" in x_stats and "most_common_count" in x_stats:
            parts.append(
                f"The most frequent category is {x_stats['most_common']}, "
                f"with {x_stats['most_common_count']} occurrences."
            )

        parts.append("This makes it easier to see which groups are most prominent in the dataset.")
        return " ".join(parts)

    def _bar_chart_agg_narrative(self, columns: Dict[str, str], stats: Dict[str, Any], title: Optional[str]) -> str:
        """Generate a more natural aggregated bar chart narrative"""
        x_col = columns.get("x", "category")
        y_col = columns.get("y", "value")

        x_label = self._pretty_label(x_col)
        y_label = self._pretty_label(y_col)

        y_stats = stats.get(y_col, {})

        parts = [
            f"This visualization compares {y_label.lower()} across different {x_label.lower()} groups."
        ]

        if "mean" in y_stats and y_stats["mean"] is not None:
            parts.append(
                f"Across all groups, the average {y_label.lower()} is {y_stats['mean']:.2f}."
            )

        if (
            "min" in y_stats and y_stats["min"] is not None and
            "max" in y_stats and y_stats["max"] is not None
        ):
            range_val = y_stats["max"] - y_stats["min"]
            parts.append(
                f"Values range from {y_stats['min']:.2f} to {y_stats['max']:.2f}, "
                f"showing a spread of {range_val:.2f}."
            )

        parts.append(
            f"Overall, the chart highlights noticeable differences in {y_label.lower()} between categories."
        )

        return " ".join(parts)

    def _line_chart_narrative(self, columns: Dict[str, str], stats: Dict[str, Any], title: Optional[str]) -> str:
        """Generate improved line chart narrative"""
        x_col = columns.get("x", "time")
        y_col = columns.get("y", "value")

        x_label = self._pretty_label(x_col)
        y_label = self._pretty_label(y_col)

        y_stats = stats.get(y_col, {})
        x_stats = stats.get(x_col, {})

        parts = [f"This line chart tracks changes in {y_label.lower()} over {x_label.lower()}."]

        if "range_days" in x_stats:
            parts.append(f"The series covers a period of {x_stats['range_days']} days.")

        if "mean" in y_stats and y_stats["mean"] is not None:
            parts.append(f"The average {y_label.lower()} is {y_stats['mean']:.2f}.")

        if (
            "min" in y_stats and y_stats["min"] is not None and
            "max" in y_stats and y_stats["max"] is not None
        ):
            parts.append(
                f"Values range from {y_stats['min']:.2f} to {y_stats['max']:.2f} over the period."
            )

        parts.append("This makes it easier to spot overall movement, peaks, and dips over time.")
        return " ".join(parts)

    def _scatter_narrative(self, columns: Dict[str, str], stats: Dict[str, Any], title: Optional[str]) -> str:
        """Generate a more natural scatter plot narrative"""
        x_col = columns.get("x", "X")
        y_col = columns.get("y", "Y")

        x_label = self._pretty_label(x_col)
        y_label = self._pretty_label(y_col)

        x_stats = stats.get(x_col, {})
        y_stats = stats.get(y_col, {})

        parts = [
            f"This scatter plot explores the relationship between {x_label.lower()} and {y_label.lower()}."
        ]

        if "mean" in x_stats and x_stats["mean"] is not None:
            parts.append(f"The average {x_label.lower()} is {x_stats['mean']:.2f}.")

        if "mean" in y_stats and y_stats["mean"] is not None:
            parts.append(f"The average {y_label.lower()} is {y_stats['mean']:.2f}.")

        if (
            "min" in y_stats and y_stats["min"] is not None and
            "max" in y_stats and y_stats["max"] is not None
        ):
            parts.append(
                f"{y_label} ranges from {y_stats['min']:.2f} to {y_stats['max']:.2f}."
            )

        parts.append(
            "The distribution of points can be used to identify clusters, unusual observations, or broad directional patterns."
        )

        return " ".join(parts)

    def _generic_narrative(self, columns: Dict[str, str], stats: Dict[str, Any], title: Optional[str]) -> str:
        """Generate more natural generic narrative"""
        pretty_cols = [self._pretty_label(col) for col in columns.values()]
        cols = ", ".join(pretty_cols)

        return (
            f"This visualization presents data for {cols}. "
            f"It is useful for identifying major patterns, differences, and notable values in the dataset."
        )

    def _generate_fallback_from_context(self, context: str) -> str:
        """Generate fallback from context when LLM fails"""
        return (
            "This visualization summarizes the selected data. "
            "It can be used to identify broad patterns, differences, and notable values based on the displayed statistics."
        )

    def _check_grounding(self, narrative: str, stats: Dict[str, Any]) -> Dict[str, Any]:
        """Check if narrative claims are grounded in the data"""
        grounding_result = {
            "is_grounded": True,
            "warnings": [],
            "verified_claims": [],
        }

        numbers_in_narrative = re.findall(r"\b\d+\.?\d*\b", narrative)
        numbers_in_narrative = [float(n) for n in numbers_in_narrative]

        stats_numbers: List[float] = []
        for _, col_stats in stats.items():
            if isinstance(col_stats, dict):
                for _, value in col_stats.items():
                    if isinstance(value, (int, float)) and value is not None:
                        stats_numbers.append(float(value))

        for num in numbers_in_narrative:
            found_match = False
            for stat_num in stats_numbers:
                if stat_num != 0 and abs(num - stat_num) / abs(stat_num) < 0.05:
                    found_match = True
                    grounding_result["verified_claims"].append(
                        f"A numeric claim in the narrative is supported by the chart statistics ({num})."
                    )
                    break
                if stat_num == 0 and num == 0:
                    found_match = True
                    grounding_result["verified_claims"].append(
                        "A numeric claim in the narrative is supported by the chart statistics (0)."
                    )
                    break

            if not found_match and num not in [0, 1, 2, 3, 4, 5, 10, 100]:
                grounding_result["warnings"].append(
                    f"The numeric value {num} could not be directly verified from the available summary statistics."
                )

        if grounding_result["warnings"]:
            grounding_result["is_grounded"] = False

        return grounding_result

    def refine_narrative(
        self,
        original_narrative: str,
        chart_type: str,
        columns: Dict[str, str],
        stats: Dict[str, Any],
        user_instruction: str,
    ) -> Dict[str, Any]:
        """Refine an existing narrative based on user instruction"""

        refinement_type = None
        instruction_lower = user_instruction.lower()

        for ref_type in self.REFINEMENT_PROMPTS:
            if ref_type in instruction_lower:
                refinement_type = ref_type
                break

        context = self._build_context(chart_type, columns, stats, None)

        prompt = f"""{context}

Original narrative: {original_narrative}

User wants to refine the narrative with this instruction: {user_instruction}

Write an updated narrative that addresses the user's request while staying grounded in the data:"""

        if self.client:
            narrative = self._generate_with_llm(prompt)
        else:
            narrative = self._apply_simple_refinement(
                original_narrative,
                user_instruction,
                stats,
                columns,
                chart_type,
            )

        grounding_result = self._check_grounding(narrative, stats)

        return {
            "narrative": narrative,
            "grounding": grounding_result,
            "refinement_instruction": user_instruction,
            "refinement_applied": refinement_type,
        }

    def _apply_simple_refinement(
        self,
        original: str,
        instruction: str,
        stats: Dict[str, Any],
        columns: Dict[str, str],
        chart_type: str,
    ) -> str:
        """Apply simple refinement without LLM"""
        instruction_lower = instruction.lower()

        if "simple" in instruction_lower or "simplify" in instruction_lower:
            sentences = original.split(". ")
            simplified = ". ".join(sentences[:2]).strip()
            return simplified if simplified.endswith(".") else simplified + "."

        if "detail" in instruction_lower or "detailed" in instruction_lower:
            additions = []
            for col, col_stats in stats.items():
                if isinstance(col_stats, dict):
                    pretty = self._pretty_label(col)
                    if "std" in col_stats and col_stats["std"] is not None:
                        additions.append(
                            f"The standard deviation for {pretty.lower()} is {col_stats['std']:.2f}."
                        )
            if additions:
                return original + " " + " ".join(additions)
            return original

        if "trend" in instruction_lower or "trends" in instruction_lower:
            return original + " The main focus here is the broader pattern visible across the data."

        if "compare" in instruction_lower:
            return original + " The comparison between groups is the most important takeaway from this view."

        if "outlier" in instruction_lower or "outliers" in instruction_lower:
            return original + " Any values that sit far from the rest should be interpreted as possible outliers."

        if "summary" in instruction_lower:
            return "Overall, " + original[0].lower() + original[1:] if len(original) > 1 else original

        return original