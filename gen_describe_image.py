"""Generate 40 Describe Image records: charts (bar, pie, line) and photos (cities, landmarks)."""
import json
from typing import Any, Dict, List, Optional

BASE_OID = 0x602229079e5ba4f0a99394a1


# At most ~3–4 labels per list; avoid long runs of category ticks or data points
_PREVIEW_N = 3

def _format_short_list(items: List[Any]) -> str:
    """Show at most _PREVIEW_N items; compact common ranges (e.g. quarters)."""
    if not items:
        return ""
    s = [str(x) for x in items]
    if len(s) >= 4 and s[:4] == ["Q1", "Q2", "Q3", "Q4"] and set(s).issubset(
        {"Q1", "Q2", "Q3", "Q4"}
    ):
        return "the four quarters (Q1–Q4)" if len(s) == 4 else ", ".join(s[:_PREVIEW_N]) + ", …"
    if len(s) > _PREVIEW_N:
        return ", ".join(s[:_PREVIEW_N]) + ", …"
    return ", ".join(s)


_PADDING_SENTENCES = [
    "The layout supports quick comparison without listing every underlying value.",
    "Overall emphasis is on structure, axes, and how groups relate rather than exhaustive figures.",
    "The graphic suits PTE-style description focused on trends and thematic vocabulary.",
    "Readers can infer general patterns from the visible grouping and scale.",
]


def _fit_word_count(text: str, min_words: int = 40, max_words: int = 50) -> str:
    text = " ".join(text.split())
    words = text.split()
    if len(words) > max_words:
        return " ".join(words[:max_words]).rstrip(",;:")
    i = 0
    while len(words) < min_words and i < len(_PADDING_SENTENCES):
        text = (text + " " + _PADDING_SENTENCES[i]).strip()
        words = text.split()
        i += 1
    while len(words) < min_words:
        text = (text + " The image invites a concise overview tied to the main topic.").strip()
        words = text.split()
    if len(words) > max_words:
        return " ".join(words[:max_words]).rstrip(",;:")
    return text


def build_describe_image_summary(
    keywords: List[str],
    test: str,
    chart: Optional[Dict[str, Any]] = None,
    *,
    min_words: int = 40,
    max_words: int = 50,
) -> str:
    """
    Summary between min_words and max_words (default 40–50).
    Uses keywords, test, and chart (when present). Lists at most a few categories,
    labels, or series names — no long runs of numbers or items.
    """
    kw = ", ".join(keywords[:8]) if keywords else ""

    if chart and chart.get("type") in ("bar", "line", "pie"):
        ct = chart["type"]
        title = (chart.get("title") or "").strip()
        title_bit = f" titled “{title}”" if title else ""

        if ct == "pie":
            labels = chart.get("labels") or []
            lbl = _format_short_list(list(labels))
            detail = (
                f"It shows shares for segments such as {lbl}"
                if lbl
                else "It shows proportional segments"
            )
        else:
            xl = (chart.get("xlabel") or "").strip()
            yl = (chart.get("ylabel") or "").strip()
            cats = chart.get("categories") or []
            cat_preview = _format_short_list(list(cats))
            series = chart.get("series") or []
            names: List[str] = []
            for s in series:
                if isinstance(s, dict) and s.get("name"):
                    names.append(str(s["name"]))
            names_preview = _format_short_list(names)
            axis = []
            if xl:
                axis.append(f"x-axis: {xl}")
            if yl:
                axis.append(f"y-axis: {yl}")
            axis_str = "; ".join(axis) if axis else ""

            parts = []
            if cat_preview:
                parts.append(f"Along the horizontal axis, {cat_preview}")
            if names_preview:
                parts.append(f"key series include {names_preview}")
            if axis_str:
                parts.append(axis_str)
            detail = "; ".join(parts) if parts else ""

        if detail:
            core = f"This {ct} chart{title_bit}. {detail}. {test}".strip()
        else:
            core = f"This {ct} chart{title_bit}. {test}".strip()
        if kw:
            core += f" Themes: {kw}."
        return _fit_word_count(core, min_words=min_words, max_words=max_words)

    # Photos or items without chart dict
    core = test.strip()
    if kw:
        core += f" Themes: {kw}."
    return _fit_word_count(core, min_words=min_words, max_words=max_words)

# Photos: (name, keywords, test, summary, image) - use pexels_query for Pexels API search
# Requires PEXELS_API_KEY env var when generating images
PHOTOS = [
    ("Paris Eiffel Tower", ["Paris", "Eiffel Tower", "France", "landmark", "city", "tourism"],
     "A photo of the Eiffel Tower in Paris, France.",
     "Photograph of the iconic Eiffel Tower in Paris, a famous landmark.",
     {"type": "photo", "pexels_query": "Paris Eiffel Tower"}),
    ("London Bridge", ["London", "bridge", "river", "UK", "cityscape", "Thames"],
     "A photo of Tower Bridge or a bridge over the River Thames in London.",
     "Photograph of an iconic bridge in London spanning the River Thames.",
     {"type": "photo", "pexels_query": "London Bridge Thames"}),
    ("New York Skyline", ["New York", "skyline", "city", "skyscrapers", "Manhattan", "urban"],
     "A photo of the New York City skyline with skyscrapers.",
     "Photograph of the New York City skyline featuring tall buildings.",
     {"type": "photo", "pexels_query": "New York City skyline"}),
    ("Tokyo Street", ["Tokyo", "Japan", "city", "street", "urban", "neon", "Asia"],
     "A photo of a busy street in Tokyo, Japan.",
     "Photograph of a vibrant Tokyo street with urban architecture.",
     {"type": "photo", "pexels_query": "Tokyo street Japan"}),
    ("Sydney Opera House", ["Sydney", "Opera House", "Australia", "landmark", "harbour", "architecture"],
     "A photo of the Sydney Opera House by the harbour.",
     "Photograph of the Sydney Opera House, an iconic Australian landmark.",
     {"type": "photo", "pexels_query": "Sydney Opera House"}),
    ("Venice Canal", ["Venice", "canal", "Italy", "gondola", "water", "Europe"],
     "A photo of a canal in Venice with boats.",
     "Photograph of a Venice canal with traditional architecture.",
     {"type": "photo", "pexels_query": "Venice canal Italy"}),
    ("Dubai Skyline", ["Dubai", "UAE", "skyscrapers", "city", "modern", "Middle East"],
     "A photo of the Dubai skyline with modern skyscrapers.",
     "Photograph of Dubai's modern skyline with tall buildings.",
     {"type": "photo", "pexels_query": "Dubai skyline"}),
    ("Barcelona Architecture", ["Barcelona", "Spain", "architecture", "city", "Gaudi", "Europe"],
     "A photo of architecture in Barcelona, Spain.",
     "Photograph of distinctive architecture in Barcelona.",
     {"type": "photo", "pexels_query": "Barcelona architecture Spain"}),
    ("San Francisco Golden Gate", ["San Francisco", "Golden Gate", "bridge", "USA", "landmark", "California"],
     "A photo of the Golden Gate Bridge in San Francisco.",
     "Photograph of the Golden Gate Bridge in San Francisco.",
     {"type": "photo", "pexels_query": "Golden Gate Bridge San Francisco"}),
    ("Rome Colosseum", ["Rome", "Colosseum", "Italy", "ancient", "landmark", "Europe"],
     "A photo of the Colosseum in Rome, Italy.",
     "Photograph of the ancient Colosseum in Rome.",
     {"type": "photo", "pexels_query": "Rome Colosseum"}),
]

# (name, keywords, test, summary, chart)
CHARTS = [
    # Bar charts
    ("Quarterly Sales by Region", ["sales", "region", "quarter", "growth", "North", "East", "trend"],
     "A bar chart showing quarterly sales figures in millions across four regions.",
     "Bar chart comparing quarterly sales across four regions, with North leading and upward growth.",
     {"type": "bar", "title": "Quarterly Sales by Region (millions)", "xlabel": "Quarter", "ylabel": "Sales (millions)",
      "categories": ["Q1", "Q2", "Q3", "Q4"],
      "series": [{"name": "North", "data": [35, 38, 42, 45]}, {"name": "South", "data": [22, 24, 26, 28]},
                 {"name": "East", "data": [28, 32, 35, 38]}, {"name": "West", "data": [25, 26, 28, 30]}]}),
    ("Energy Sources Distribution", ["energy", "renewable", "fossil", "percentage", "coal", "solar"],
     "A pie chart displaying the distribution of energy sources.",
     "Pie chart showing energy mix with renewables, natural gas, coal, nuclear, oil, and other.",
     {"type": "pie", "title": "Energy Sources Distribution (%)",
      "labels": ["Renewables", "Natural Gas", "Coal", "Nuclear", "Oil", "Other"], "values": [35, 28, 22, 10, 3, 2]}),
    ("Population by City", ["population", "city", "urban", "million", "comparison"],
     "A bar chart comparing population figures for major cities.",
     "Bar chart showing population in millions for five major cities.",
     {"type": "bar", "title": "Population by City (millions)", "xlabel": "City", "ylabel": "Population (millions)",
      "categories": ["Tokyo", "Delhi", "Shanghai", "São Paulo", "Mumbai"],
      "series": [{"name": "Population", "data": [37, 32, 28, 22, 20]}]}),
    ("Annual Rainfall by Month", ["rainfall", "month", "precipitation", "climate", "season"],
     "A bar chart showing average monthly rainfall in millimetres.",
     "Bar chart of average monthly rainfall throughout the year.",
     {"type": "bar", "title": "Average Monthly Rainfall (mm)", "xlabel": "Month", "ylabel": "Rainfall (mm)",
      "categories": ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"],
      "series": [{"name": "Rainfall", "data": [45, 38, 52, 68, 85, 92, 88, 75, 62, 55, 48, 42]}]}),
    ("Export Revenue by Sector", ["export", "revenue", "sector", "industry", "economy"],
     "A bar chart comparing export revenue across economic sectors.",
     "Bar chart showing export revenue by sector in billions.",
     {"type": "bar", "title": "Export Revenue by Sector (billions)", "xlabel": "Sector", "ylabel": "Revenue (billions)",
      "categories": ["Tech", "Manufacturing", "Agriculture", "Mining", "Services"],
      "series": [{"name": "Revenue", "data": [120, 95, 45, 38, 72]}]}),
    ("Market Share by Company", ["market", "share", "company", "percentage", "competition"],
     "A pie chart showing market share distribution among competitors.",
     "Pie chart of market share across five major companies.",
     {"type": "pie", "title": "Market Share by Company (%)",
      "labels": ["Company A", "Company B", "Company C", "Company D", "Others"], "values": [35, 28, 18, 12, 7]}),
    ("Website Traffic by Source", ["traffic", "website", "source", "digital", "marketing"],
     "A bar chart displaying website traffic by referral source.",
     "Bar chart of monthly website visits by traffic source.",
     {"type": "bar", "title": "Website Traffic by Source (thousands)", "xlabel": "Source", "ylabel": "Visits (thousands)",
      "categories": ["Organic", "Direct", "Social", "Email", "Referral"],
      "series": [{"name": "Visits", "data": [45, 32, 28, 15, 12]}]}),
    ("Temperature Trend", ["temperature", "trend", "climate", "year", "increase"],
     "A line chart showing average annual temperature change over a decade.",
     "Line chart of average annual temperature from 2014 to 2024.",
     {"type": "line", "title": "Average Annual Temperature (°C)", "xlabel": "Year", "ylabel": "Temperature (°C)",
      "categories": ["2014", "2016", "2018", "2020", "2022", "2024"],
      "series": [{"name": "Temperature", "data": [14.2, 14.5, 14.8, 15.1, 15.4, 15.7]}]}),
    ("Budget Allocation", ["budget", "allocation", "department", "spending", "percentage"],
     "A pie chart showing budget allocation across departments.",
     "Pie chart of budget allocation by department.",
     {"type": "pie", "title": "Budget Allocation by Department (%)",
      "labels": ["Salaries", "Operations", "Marketing", "R&D", "Other"], "values": [45, 25, 12, 10, 8]}),
    ("Student Enrollment", ["enrollment", "students", "university", "year", "growth"],
     "A bar chart showing student enrollment over five years.",
     "Bar chart of university enrollment from 2019 to 2024.",
     {"type": "bar", "title": "Student Enrollment by Year", "xlabel": "Year", "ylabel": "Students (thousands)",
      "categories": ["2019", "2020", "2021", "2022", "2023", "2024"],
      "series": [{"name": "Enrollment", "data": [18, 19, 20, 22, 24, 26]}]}),
    ("Carbon Emissions by Country", ["carbon", "emissions", "country", "climate", "pollution"],
     "A bar chart comparing carbon emissions across six countries.",
     "Bar chart of carbon emissions in tonnes per capita by country.",
     {"type": "bar", "title": "Carbon Emissions by Country (tonnes/capita)", "xlabel": "Country", "ylabel": "Emissions",
      "categories": ["USA", "China", "India", "Germany", "UK", "Japan"],
      "series": [{"name": "Emissions", "data": [14.9, 7.4, 1.9, 8.0, 5.5, 8.7]}]}),
    ("Internet Usage by Age Group", ["internet", "usage", "age", "hours", "demographic"],
     "A pie chart showing average daily internet usage by age group.",
     "Pie chart of internet usage share by age group.",
     {"type": "pie", "title": "Internet Usage by Age Group (%)",
      "labels": ["18-24", "25-34", "35-44", "45-54", "55+"], "values": [28, 32, 22, 12, 6]}),
    ("Retail Sales by Quarter", ["retail", "sales", "quarter", "revenue", "trend"],
     "A line chart showing retail sales growth across quarters.",
     "Line chart of retail sales in millions from Q1 to Q4.",
     {"type": "line", "title": "Retail Sales by Quarter (millions)", "xlabel": "Quarter", "ylabel": "Sales (millions)",
      "categories": ["Q1", "Q2", "Q3", "Q4"],
      "series": [{"name": "2023", "data": [85, 92, 88, 105]}, {"name": "2024", "data": [90, 98, 95, 112]}]}),
    ("Tourist Arrivals", ["tourist", "arrivals", "destination", "tourism", "visitors"],
     "A bar chart of annual tourist arrivals at five destinations.",
     "Bar chart comparing tourist arrivals in millions by destination.",
     {"type": "bar", "title": "Tourist Arrivals (millions)", "xlabel": "Destination", "ylabel": "Arrivals (millions)",
      "categories": ["France", "Spain", "USA", "Italy", "UK"],
      "series": [{"name": "Arrivals", "data": [89, 82, 76, 65, 40]}]}),
    ("Employment by Sector", ["employment", "sector", "jobs", "economy", "workforce"],
     "A pie chart showing employment distribution across sectors.",
     "Pie chart of employment share by economic sector.",
     {"type": "pie", "title": "Employment by Sector (%)",
      "labels": ["Services", "Manufacturing", "Agriculture", "Construction", "Other"], "values": [55, 18, 5, 8, 14]}),
    ("Electricity Consumption", ["electricity", "consumption", "month", "usage", "demand"],
     "A line chart of monthly electricity consumption in megawatts.",
     "Line chart of electricity consumption throughout the year.",
     {"type": "line", "title": "Monthly Electricity Consumption (MW)", "xlabel": "Month", "ylabel": "Consumption (MW)",
      "categories": ["Jan", "Mar", "May", "Jul", "Sep", "Nov"],
      "series": [{"name": "Consumption", "data": [420, 380, 350, 480, 410, 450]}]}),
    ("Product Sales by Category", ["product", "sales", "category", "revenue", "comparison"],
     "A bar chart comparing product sales across categories.",
     "Bar chart of sales revenue by product category.",
     {"type": "bar", "title": "Product Sales by Category (millions)", "xlabel": "Category", "ylabel": "Sales (millions)",
      "categories": ["Electronics", "Clothing", "Food", "Home", "Sports"],
      "series": [{"name": "Sales", "data": [85, 62, 95, 48, 32]}]}),
    ("Water Usage by Sector", ["water", "usage", "sector", "consumption", "resource"],
     "A pie chart showing water usage by sector.",
     "Pie chart of water consumption by agricultural, industrial, and domestic use.",
     {"type": "pie", "title": "Water Usage by Sector (%)",
      "labels": ["Agriculture", "Industry", "Domestic", "Other"], "values": [70, 20, 8, 2]}),
    ("House Price Index", ["house", "price", "index", "property", "trend"],
     "A line chart showing the house price index over six years.",
     "Line chart of house price index from 2018 to 2024.",
     {"type": "line", "title": "House Price Index", "xlabel": "Year", "ylabel": "Index",
      "categories": ["2018", "2019", "2020", "2021", "2022", "2023", "2024"],
      "series": [{"name": "Index", "data": [100, 103, 105, 112, 125, 118, 122]}]}),
    ("Vehicle Sales by Type", ["vehicle", "sales", "type", "automotive", "market"],
     "A bar chart comparing vehicle sales by type.",
     "Bar chart of vehicle sales for cars, SUVs, and electric vehicles.",
     {"type": "bar", "title": "Vehicle Sales by Type (thousands)", "xlabel": "Type", "ylabel": "Sales (thousands)",
      "categories": ["Sedan", "SUV", "Electric", "Truck", "Hybrid"],
      "series": [{"name": "Sales", "data": [45, 62, 28, 38, 22]}]}),
    ("Research Funding", ["research", "funding", "field", "science", "investment"],
     "A pie chart showing research funding allocation by field.",
     "Pie chart of research funding distribution across disciplines.",
     {"type": "pie", "title": "Research Funding by Field (%)",
      "labels": ["Health", "Engineering", "Physical", "Social", "Other"], "values": [35, 25, 20, 12, 8]}),
    ("Unemployment Rate", ["unemployment", "rate", "year", "economy", "labour"],
     "A line chart of unemployment rate over eight years.",
     "Line chart of annual unemployment rate from 2016 to 2024.",
     {"type": "line", "title": "Unemployment Rate (%)", "xlabel": "Year", "ylabel": "Rate (%)",
      "categories": ["2016", "2017", "2018", "2019", "2020", "2021", "2022", "2023"],
      "series": [{"name": "Rate", "data": [4.9, 4.4, 3.9, 3.5, 8.1, 5.4, 3.6, 3.7]}]}),
    ("Coffee Consumption", ["coffee", "consumption", "country", "beverage", "per capita"],
     "A bar chart of per capita coffee consumption by country.",
     "Bar chart comparing coffee consumption in kg per person.",
     {"type": "bar", "title": "Coffee Consumption (kg per capita)", "xlabel": "Country", "ylabel": "kg per capita",
      "categories": ["Finland", "Norway", "Iceland", "Denmark", "Sweden"],
      "series": [{"name": "Consumption", "data": [12.0, 9.9, 9.0, 8.7, 8.2]}]}),
    ("Mobile App Downloads", ["mobile", "app", "downloads", "category", "digital"],
     "A pie chart of app downloads by category.",
     "Pie chart showing app download share by category.",
     {"type": "pie", "title": "App Downloads by Category (%)",
      "labels": ["Games", "Social", "Entertainment", "Productivity", "Other"], "values": [25, 22, 18, 15, 20]}),
    ("Solar Panel Installations", ["solar", "panel", "installation", "renewable", "growth"],
     "A line chart of annual solar panel installations.",
     "Line chart of solar installations from 2018 to 2024.",
     {"type": "line", "title": "Solar Panel Installations (GW)", "xlabel": "Year", "ylabel": "Capacity (GW)",
      "categories": ["2018", "2019", "2020", "2021", "2022", "2023"],
      "series": [{"name": "Installations", "data": [100, 115, 135, 168, 240, 310]}]}),
    ("Book Sales by Genre", ["book", "sales", "genre", "publishing", "literature"],
     "A bar chart of book sales by genre.",
     "Bar chart comparing book sales across fiction, non-fiction, and other genres.",
     {"type": "bar", "title": "Book Sales by Genre (millions)", "xlabel": "Genre", "ylabel": "Sales (millions)",
      "categories": ["Fiction", "Non-fiction", "Children", "Educational", "Reference"],
      "series": [{"name": "Sales", "data": [120, 85, 65, 45, 28]}]}),
    ("Transport Mode Share", ["transport", "mode", "share", "commute", "urban"],
     "A pie chart of daily commute transport mode share.",
     "Pie chart showing how people get to work.",
     {"type": "pie", "title": "Commute Transport Mode Share (%)",
      "labels": ["Car", "Public", "Walk", "Cycle", "Other"], "values": [45, 28, 12, 8, 7]}),
    ("Company Revenue Growth", ["revenue", "growth", "company", "quarter", "performance"],
     "A line chart comparing company revenue across two years.",
     "Line chart of quarterly revenue for two consecutive years.",
     {"type": "line", "title": "Quarterly Revenue (millions)", "xlabel": "Quarter", "ylabel": "Revenue (millions)",
      "categories": ["Q1", "Q2", "Q3", "Q4"],
      "series": [{"name": "2023", "data": [120, 135, 128, 155]}, {"name": "2024", "data": [130, 145, 140, 165]}]}),
    ("Air Quality Index", ["air", "quality", "index", "pollution", "city"],
     "A bar chart of average air quality index by city.",
     "Bar chart comparing air quality index across cities.",
     {"type": "bar", "title": "Air Quality Index by City", "xlabel": "City", "ylabel": "AQI",
      "categories": ["Sydney", "Tokyo", "London", "Delhi", "Beijing"],
      "series": [{"name": "AQI", "data": [42, 58, 55, 175, 142]}]}),
    ("Healthcare Expenditure", ["healthcare", "expenditure", "country", "spending", "GDP"],
     "A pie chart of healthcare spending as share of GDP.",
     "Pie chart showing healthcare expenditure by country.",
     {"type": "pie", "title": "Healthcare Expenditure (% of GDP)",
      "labels": ["USA", "Germany", "France", "UK", "Japan", "Other"], "values": [17, 12, 11, 10, 11, 39]}),
    ("Online Course Enrollments", ["online", "course", "enrollment", "education", "platform"],
     "A line chart of online course enrollments over six months.",
     "Line chart of monthly course enrollments.",
     {"type": "line", "title": "Monthly Course Enrollments (thousands)", "xlabel": "Month", "ylabel": "Enrollments",
      "categories": ["Jan", "Feb", "Mar", "Apr", "May", "Jun"],
      "series": [{"name": "Enrollments", "data": [28, 32, 38, 45, 42, 48]}]}),
    ("Recycling Rates by Material", ["recycling", "rate", "material", "waste", "environment"],
     "A bar chart of recycling rates for different materials.",
     "Bar chart showing recycling rates by material type.",
     {"type": "bar", "title": "Recycling Rates by Material (%)", "xlabel": "Material", "ylabel": "Rate (%)",
      "categories": ["Paper", "Glass", "Plastic", "Metal", "Organic"],
      "series": [{"name": "Rate", "data": [68, 74, 32, 55, 42]}]}),
    ("Subscription Types", ["subscription", "type", "streaming", "media", "revenue"],
     "A pie chart of streaming subscription revenue by type.",
     "Pie chart of subscription revenue by streaming service type.",
     {"type": "pie", "title": "Streaming Revenue by Type (%)",
      "labels": ["Video", "Music", "Gaming", "News", "Other"], "values": [45, 25, 15, 8, 7]}),
    ("Bicycle Sales", ["bicycle", "sales", "year", "cycling", "trend"],
     "A line chart of annual bicycle sales.",
     "Line chart of bicycle sales from 2018 to 2024.",
     {"type": "line", "title": "Annual Bicycle Sales (millions)", "xlabel": "Year", "ylabel": "Sales (millions)",
      "categories": ["2018", "2019", "2020", "2021", "2022", "2023"],
      "series": [{"name": "Sales", "data": [18, 19, 22, 21, 20, 19]}]}),
    ("Food Waste by Sector", ["food", "waste", "sector", "sustainability", "consumption"],
     "A bar chart of food waste by sector.",
     "Bar chart showing food waste in tonnes by sector.",
     {"type": "bar", "title": "Food Waste by Sector (million tonnes)", "xlabel": "Sector", "ylabel": "Waste (mt)",
      "categories": ["Household", "Retail", "Restaurant", "Farm", "Processing"],
      "series": [{"name": "Waste", "data": [42, 12, 8, 15, 10]}]}),
    ("Internet Speed by Country", ["internet", "speed", "country", "broadband", "Mbps"],
     "A bar chart comparing average internet speeds by country.",
     "Bar chart of average download speed in Mbps by country.",
     {"type": "bar", "title": "Average Internet Speed (Mbps)", "xlabel": "Country", "ylabel": "Speed (Mbps)",
      "categories": ["Singapore", "South Korea", "Japan", "USA", "UK"],
      "series": [{"name": "Speed", "data": [255, 250, 200, 150, 85]}]}),
    ("Remote Work Adoption", ["remote", "work", "adoption", "percentage", "trend"],
     "A pie chart of remote work adoption by company size.",
     "Pie chart showing remote work adoption by company size.",
     {"type": "pie", "title": "Remote Work Adoption by Company Size (%)",
      "labels": ["Large", "Medium", "Small", "Startup"], "values": [75, 62, 45, 88]}),
    ("Battery Electric Vehicle Sales", ["electric", "vehicle", "sales", "EV", "automotive"],
     "A line chart of battery electric vehicle sales growth.",
     "Line chart of EV sales from 2019 to 2024.",
     {"type": "line", "title": "EV Sales (millions)", "xlabel": "Year", "ylabel": "Sales (millions)",
      "categories": ["2019", "2020", "2021", "2022", "2023", "2024"],
      "series": [{"name": "EV Sales", "data": [2.2, 3.2, 5.5, 8.0, 12.0, 16.5]}]}),
    ("Gym Membership by Age", ["gym", "membership", "age", "fitness", "demographic"],
     "A bar chart of gym membership by age group.",
     "Bar chart showing gym membership share by age.",
     {"type": "bar", "title": "Gym Membership by Age Group (%)", "xlabel": "Age", "ylabel": "Membership (%)",
      "categories": ["18-24", "25-34", "35-44", "45-54", "55+"],
      "series": [{"name": "Membership", "data": [28, 32, 22, 12, 6]}]}),
    ("Cloud Service Market", ["cloud", "market", "provider", "share", "technology"],
     "A pie chart of cloud service market share.",
     "Pie chart of cloud infrastructure market share by provider.",
     {"type": "pie", "title": "Cloud Market Share (%)",
      "labels": ["AWS", "Azure", "Google", "Alibaba", "Others"], "values": [32, 22, 10, 5, 31]}),
    ("Patent Applications", ["patent", "application", "year", "innovation", "growth"],
     "A line chart of patent applications over six years.",
     "Line chart of annual patent applications.",
     {"type": "line", "title": "Patent Applications (thousands)", "xlabel": "Year", "ylabel": "Applications",
      "categories": ["2018", "2019", "2020", "2021", "2022", "2023"],
      "series": [{"name": "Applications", "data": [308, 321, 327, 342, 348, 355]}]}),
    ("Cinema Attendance", ["cinema", "attendance", "year", "box office", "film"],
     "A bar chart of annual cinema attendance.",
     "Bar chart of cinema visits in millions by year.",
     {"type": "bar", "title": "Cinema Attendance (millions)", "xlabel": "Year", "ylabel": "Attendance (millions)",
      "categories": ["2018", "2019", "2020", "2021", "2022", "2023"],
      "series": [{"name": "Attendance", "data": [165, 168, 45, 75, 105, 120]}]}),
    ("Plastic Waste by Type", ["plastic", "waste", "type", "recycling", "environment"],
     "A pie chart of plastic waste by type.",
     "Pie chart showing plastic waste composition.",
     {"type": "pie", "title": "Plastic Waste by Type (%)",
      "labels": ["Packaging", "Construction", "Textiles", "Consumer", "Other"], "values": [40, 20, 14, 12, 14]}),
]


def main():
    records = []
    n_charts = 30
    n_photos = 10
    for i in range(40):
        if i < n_charts:
            name, keywords, test, _old_summary, chart = CHARTS[i % len(CHARTS)]
            rec = {
                "_id": {"$oid": f"{BASE_OID + i:024x}"},
                "id": i + 1,
                "skill": "describe_image",
                "name": f"image{i + 1}.png",
                "role": 1,
                "keywords": keywords,
                "test": test,
                "summary": build_describe_image_summary(keywords, test, chart),
                "chart": chart,
                "image_path": f"describeimage/image{i + 1}.png",
                "isReal": False,
            }
        else:
            j = i - n_charts
            name, keywords, test, _old_summary, image = PHOTOS[j % len(PHOTOS)]
            rec = {
                "_id": {"$oid": f"{BASE_OID + i:024x}"},
                "id": i + 1,
                "skill": "describe_image",
                "name": f"image{i + 1}.png",
                "role": 1,
                "keywords": keywords,
                "test": test,
                "summary": build_describe_image_summary(keywords, test, None),
                "image": image,
                "image_path": f"describeimage/image{i + 1}.png",
                "isReal": False,
            }
        records.append(rec)
    with open("script_describeimage.json", "w", encoding="utf-8") as f:
        json.dump(records, f, indent=2, ensure_ascii=False)
    print(f"Wrote {len(records)} records ({n_charts} charts, {n_photos} photos) to script_describeimage.json")


if __name__ == "__main__":
    main()
