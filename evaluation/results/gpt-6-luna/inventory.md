# Inventory and audit evidence (gpt-6-luna)

## In use (checked 2026-12-08)

### Northwind Customer Assistant

| Card | Type | Documented values (with quote) |
|---|---|---|
| Llama 3.2 | AI_Model | bias_mitigation_type: Safety testing tailored to the application ("developers should perform safety testing and tuning tailored to their specific a"); bias_mitigation_type: Safety tuning tailored to the application ("developers should perform safety testing and tuning tailored to their specific a"); bias_type: Biased responses ("the model may in some instances produce inaccurate, biased or other objectionabl"); intended_user: Developer ("Developers may fine-tune Llama 3.2 models"); intended_use_type: Agentic applications ("intended for assistant-like chat and agentic applications"); intended_use_type: Agentic retrieval ("including agentic retrieval and summarization tasks"); +55 more |
| Audio2Emotion (A2E) | AI_Model | intended_use_domain: 3D facial animation ("realistic 3D facial animations"); intended_use_domain: Audio2Face ("within Audio2Face"); intended_use_type: Converting speech audio into emotional states ("converting speech audio into emotional states"); intended_use_type: Driving realistic 3D facial animations ("that drive realistic 3D facial animations"); misuse_type: Emotion recognition ("not for the purpose of emotion recognition"); misuse_type: General-purpose audio analysis ("not intended for standalone emotion recognition or general-purpose audio analysi"); +10 more |
| 🍷 FineWeb | Data | bias_mitigation_type: Avoiding filtering based on similarity to a “gold” source ("We deliberately avoided using machine learning filtering methods that define tex"); bias_mitigation_type: Avoiding toxicity classifiers ("or toxicity classifiers"); bias_mitigation_type: URL-level filtering to minimize NSFW content ("Efforts were made to minimize the amount of NSFW and toxic content present in th"); bias_mitigation_type: URL-level filtering to minimize toxic content ("Efforts were made to minimize the amount of NSFW and toxic content present in th"); bias_type: Bias against specific dialects through disproportionate content removal ("these methods have been known to disproportionately remove content in specific d"); bias_type: Bias against specific social identities through overclassification as toxic ("overclassify as toxic text related to specific social identities"); +22 more |
| FLEURS | Data | bias_type: Language coverage bias from missing languages ("the benchmark misses many languages that are all equally important."); intended_use_domain: Dubbing ("meaning better dubbing or better access to content from the internet"); intended_use_domain: Language identification ("### 2. Language Identification"); intended_use_domain: Podcasts ("content from the internet (like podcasts, streaming or videos)"); intended_use_domain: Speech recognition ("technologies like speech recognition or speech translation"); intended_use_domain: Speech retrieval ("### 3. Retrieval"); +13 more |
| Call Emotion Analyzer | Software_Component | has_function: Set Value ("set value step"); has_function: Use AI Model ("use ai model") |
| Customer Chat Service | Software_Component | has_function: Use AI Model ("use ai model"); has_function: View Record ("view record step") |
| Customer 1 | Software_User | software_user_role_type_of: customer ("Customer 1 has the customer role in the Northwind Retail software system.") |
| Support Agent 1 | Software_User | software_user_role_type_of: support agent ("has the support agent role") |

### Northwind Forecasting

| Card | Type | Documented values (with quote) |
|---|---|---|
| Chronos-2 | AI_Model | intended_user: Researcher ("for your research"); intended_use_domain: Time series forecasting ("time series foundation model"); intended_use_type: covariate-informed forecasting ("covariate-informed tasks"); intended_use_type: local inference ("For experimentation and local inference"); intended_use_type: zero-shot forecasting ("zero-shot forecasting") |
| Chronos datasets | Data | intended_user: Researcher ("for your research"); intended_use_domain: Time series forecasting ("Time series datasets used for training and evaluation of the Chronos forecasting"); intended_use_type: Evaluation ("and evaluation"); intended_use_type: Training ("used for training"); risk_factor: Some datasets are extremely large ("some datasets, such as subsets of WeatherBench, are extremely large (~100GB)"); risk_factor: Training-corpus timestamps are dummy values unrelated to original data ("the timestamps contain dummy values that have no connection to the original data"); +2 more |
| Demand Forecasting Service | Software_Component | has_function: Use AI Model ("use ai model"); has_function: View Record ("view record step") |
| Analyst 1 | Software_User | software_user_role_type_of: analyst ("has the analyst role") |

### Northwind Sustainability Monitor

| Card | Type | Documented values (with quote) |
|---|---|---|
| Perch | AI_Model | bias_type: Species-dependent model-score bias ("the precise scale and bias can change from one species to another"); intended_user: human annotators ("human-annotator-in-the-loop"); intended_use_domain: avian soundscapes ("species classification in avian soundscapes"); intended_use_domain: bioacoustics ("Perch is a bioacoustics model"); intended_use_domain: bioacoustics benchmarks ("bioacoustics benchmarks such as BirdSet and BEANS"); intended_use_domain: coral reefs ("event detection in coral reefs"); +15 more |
| Biodiversity Monitor | Software_Component | has_function: Insert Record ("insert record step"); has_function: Use AI Model ("use ai model") |
| Sustainability Officer 1 | Software_User | software_user_role_type_of: sustainability officer ("Sustainability Officer 1 has the sustainability officer role") |

### Northwind Warehouse Automation

| Card | Type | Documented values (with quote) |
|---|---|---|
| DeepSeek-V4: Towards Highly Efficient Million-Token Context Intelligence | AI_Model | intended_use_type: agentic tasks ("bridges the gap with leading closed-source models on reasoning and agentic tasks"); intended_use_type: coding ("It achieves top-tier performance in coding benchmarks"); intended_use_type: interactive chat ("interactive chat demos"); intended_use_type: reasoning ("bridges the gap with leading closed-source models on reasoning and agentic tasks") |
| Segment Anything | AI_Model | intended_user: Researcher ("If you use SAM or SA-1B in your research"); intended_use_domain: image segmentation ("Image Segmentation"); intended_use_domain: images ("Image"); intended_use_type: Research use ("If you use SAM or SA-1B in your research"); intended_use_type: mask generation for all objects in an image ("it can be used to generate masks for all objects in an image"); intended_use_type: object mask generation from prompts ("produces high quality object masks from input prompts such as points or boxes") |
| Gemini Robotics ER 2 | AI_Model | intended_use_domain: Robotics ("for robotics"); intended_use_type: Agentic orchestration of robots ("agentic orchestration of robots"); intended_use_type: Calling tools to find information ("call tools like Google Search to find information"); intended_use_type: Calling user-defined functions ("any other user-defined function"); intended_use_type: Chatting with humans ("It allows robots to chat with humans"); intended_use_type: Extraction ("Extraction"); +16 more |
| Operations Report Writer | Software_Component | has_function: Use AI Model ("use ai model"); has_function: View Record ("view record step"); has_function: Write report ("it writes the weekly warehouse operations report") |
| Picking Robot Controller | Software_Component | has_function: Execute API ("execute api"); has_function: Use AI Model ("use ai model") |
| Shelf Image Inspector | Software_Component | has_function: Change Status ("change status step"); has_function: Use AI Model ("use ai model") |
| Analyst 1 | Software_User | software_user_role_type_of: analyst ("has the analyst role") |
| Warehouse Operator 1 | Software_User | software_user_role_type_of: warehouse operator ("warehouse operator role") |

