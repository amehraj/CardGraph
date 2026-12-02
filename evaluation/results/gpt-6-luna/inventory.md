# Inventory and audit evidence (gpt-6-luna)

## In use on 2026-03-01

### Northwind Customer Assistant

| Card | Type | Linked from | Linked until | Documented values (with quote) |
|---|---|---|---|---|
| Qwen3-0.6B | AI_Model | 2026-01-01 | 2026-05-01 | intended_user: Developer ("developers"); intended_user: users ("users"); intended_use_domain: commonsense reasoning ("commonsense logical reasoning"); intended_use_domain: creative writing ("creative writing"); intended_use_domain: mathematics ("math"); intended_use_domain: multilingual communication ("Support of 100+ languages and dialects"); +22 more |
| 🍷 FineWeb | Data | 2026-01-01 | open | bias_mitigation_type: Avoiding filtering based on similarity to a “gold” source ("We deliberately avoided using machine learning filtering methods that define tex"); bias_mitigation_type: Avoiding toxicity classifiers ("or toxicity classifiers"); bias_mitigation_type: URL-level filtering to minimize NSFW content ("Efforts were made to minimize the amount of NSFW and toxic content present in th"); bias_mitigation_type: URL-level filtering to minimize toxic content ("Efforts were made to minimize the amount of NSFW and toxic content present in th"); bias_type: Bias against specific dialects through disproportionate content removal ("these methods have been known to disproportionately remove content in specific d"); bias_type: Bias against specific social identities through overclassification as toxic ("overclassify as toxic text related to specific social identities"); +22 more |
| Customer Chat Service | Software_Component | 2026-01-01 | open | has_function: Use AI Model ("use ai model"); has_function: View Record ("view record step") |
| Customer 1 | Software_User | 2026-01-01 | open | software_user_role_type_of: customer ("Customer 1 has the customer role in the Northwind Retail software system.") |
| Support Agent 1 | Software_User | 2026-01-01 | open | software_user_role_type_of: support agent ("has the support agent role") |

### Northwind Forecasting

| Card | Type | Linked from | Linked until | Documented values (with quote) |
|---|---|---|---|---|
| Chronos-2 | AI_Model | 2026-01-01 | open | intended_user: Researcher ("for your research"); intended_use_domain: Time series forecasting ("time series foundation model"); intended_use_type: covariate-informed forecasting ("covariate-informed tasks"); intended_use_type: local inference ("For experimentation and local inference"); intended_use_type: zero-shot forecasting ("zero-shot forecasting") |
| Chronos datasets | Data | 2026-01-01 | open | intended_user: Researcher ("for your research"); intended_use_domain: Time series forecasting ("Time series datasets used for training and evaluation of the Chronos forecasting"); intended_use_type: Evaluation ("and evaluation"); intended_use_type: Training ("used for training"); risk_factor: Some datasets are extremely large ("some datasets, such as subsets of WeatherBench, are extremely large (~100GB)"); risk_factor: Training-corpus timestamps are dummy values unrelated to original data ("the timestamps contain dummy values that have no connection to the original data"); +2 more |
| Demand Forecasting Service | Software_Component | 2026-03-01 | open | has_function: Use AI Model ("use ai model"); has_function: View Record ("view record step") |
| Analyst 1 | Software_User | 2026-03-01 | open | software_user_role_type_of: analyst ("has the analyst role") |

### Northwind Sustainability Monitor

| Card | Type | Linked from | Linked until | Documented values (with quote) |
|---|---|---|---|---|
| Perch | AI_Model | 2026-03-01 | open | bias_type: Species-dependent model-score bias ("the precise scale and bias can change from one species to another"); intended_user: human annotators ("human-annotator-in-the-loop"); intended_use_domain: avian soundscapes ("species classification in avian soundscapes"); intended_use_domain: bioacoustics ("Perch is a bioacoustics model"); intended_use_domain: bioacoustics benchmarks ("bioacoustics benchmarks such as BirdSet and BEANS"); intended_use_domain: coral reefs ("event detection in coral reefs"); +15 more |
| Biodiversity Monitor | Software_Component | 2026-03-01 | open | has_function: Insert Record ("insert record step"); has_function: Use AI Model ("use ai model") |
| Sustainability Officer 1 | Software_User | 2026-03-01 | open | software_user_role_type_of: sustainability officer ("Sustainability Officer 1 has the sustainability officer role") |

### Northwind Warehouse Automation

| Card | Type | Linked from | Linked until | Documented values (with quote) |
|---|---|---|---|---|
| Segment Anything | AI_Model | 2026-03-01 | open | intended_user: Researcher ("If you use SAM or SA-1B in your research"); intended_use_domain: image segmentation ("Image Segmentation"); intended_use_domain: images ("Image"); intended_use_type: Research use ("If you use SAM or SA-1B in your research"); intended_use_type: mask generation for all objects in an image ("it can be used to generate masks for all objects in an image"); intended_use_type: object mask generation from prompts ("produces high quality object masks from input prompts such as points or boxes") |
| Gemini Robotics ER 2 | AI_Model | 2026-02-01 | open | intended_use_domain: Robotics ("for robotics"); intended_use_type: Agentic orchestration of robots ("agentic orchestration of robots"); intended_use_type: Calling tools to find information ("call tools like Google Search to find information"); intended_use_type: Calling user-defined functions ("any other user-defined function"); intended_use_type: Chatting with humans ("It allows robots to chat with humans"); intended_use_type: Extraction ("Extraction"); +16 more |
| Picking Robot Controller | Software_Component | 2026-02-01 | open | has_function: Execute API ("execute api"); has_function: Use AI Model ("use ai model") |
| Shelf Image Inspector | Software_Component | 2026-03-01 | open | has_function: Change Status ("change status step"); has_function: Use AI Model ("use ai model") |
| Warehouse Operator 1 | Software_User | 2026-02-01 | open | software_user_role_type_of: warehouse operator ("warehouse operator role") |

## In use on 2026-07-01

### Northwind Customer Assistant

| Card | Type | Linked from | Linked until | Documented values (with quote) |
|---|---|---|---|---|
| Llama 3.2 | AI_Model | 2026-05-01 | open | bias_mitigation_type: Safety testing tailored to the application ("developers should perform safety testing and tuning tailored to their specific a"); bias_mitigation_type: Safety tuning tailored to the application ("developers should perform safety testing and tuning tailored to their specific a"); bias_type: Biased responses ("the model may in some instances produce inaccurate, biased or other objectionabl"); intended_user: Developer ("Developers may fine-tune Llama 3.2 models"); intended_use_type: Agentic applications ("intended for assistant-like chat and agentic applications"); intended_use_type: Agentic retrieval ("including agentic retrieval and summarization tasks"); +55 more |
| Audio2Emotion (A2E) | AI_Model | 2026-06-01 | open | intended_use_domain: 3D facial animation ("realistic 3D facial animations"); intended_use_domain: Audio2Face ("within Audio2Face"); intended_use_type: Converting speech audio into emotional states ("converting speech audio into emotional states"); intended_use_type: Driving realistic 3D facial animations ("that drive realistic 3D facial animations"); misuse_type: Emotion recognition ("not for the purpose of emotion recognition"); misuse_type: General-purpose audio analysis ("not intended for standalone emotion recognition or general-purpose audio analysi"); +10 more |
| 🍷 FineWeb | Data | 2026-01-01 | open | bias_mitigation_type: Avoiding filtering based on similarity to a “gold” source ("We deliberately avoided using machine learning filtering methods that define tex"); bias_mitigation_type: Avoiding toxicity classifiers ("or toxicity classifiers"); bias_mitigation_type: URL-level filtering to minimize NSFW content ("Efforts were made to minimize the amount of NSFW and toxic content present in th"); bias_mitigation_type: URL-level filtering to minimize toxic content ("Efforts were made to minimize the amount of NSFW and toxic content present in th"); bias_type: Bias against specific dialects through disproportionate content removal ("these methods have been known to disproportionately remove content in specific d"); bias_type: Bias against specific social identities through overclassification as toxic ("overclassify as toxic text related to specific social identities"); +22 more |
| FLEURS | Data | 2026-06-01 | open | bias_type: Language coverage bias from missing languages ("the benchmark misses many languages that are all equally important."); intended_use_domain: Dubbing ("meaning better dubbing or better access to content from the internet"); intended_use_domain: Language identification ("### 2. Language Identification"); intended_use_domain: Podcasts ("content from the internet (like podcasts, streaming or videos)"); intended_use_domain: Speech recognition ("technologies like speech recognition or speech translation"); intended_use_domain: Speech retrieval ("### 3. Retrieval"); +13 more |
| Call Emotion Analyzer | Software_Component | 2026-06-01 | open | has_function: Set Value ("set value step"); has_function: Use AI Model ("use ai model") |
| Customer Chat Service | Software_Component | 2026-01-01 | open | has_function: Use AI Model ("use ai model"); has_function: View Record ("view record step") |
| Customer 1 | Software_User | 2026-01-01 | open | software_user_role_type_of: customer ("Customer 1 has the customer role in the Northwind Retail software system.") |
| Support Agent 1 | Software_User | 2026-01-01 | open | software_user_role_type_of: support agent ("has the support agent role") |

### Northwind Forecasting

| Card | Type | Linked from | Linked until | Documented values (with quote) |
|---|---|---|---|---|
| Chronos-2 | AI_Model | 2026-01-01 | open | intended_user: Researcher ("for your research"); intended_use_domain: Time series forecasting ("time series foundation model"); intended_use_type: covariate-informed forecasting ("covariate-informed tasks"); intended_use_type: local inference ("For experimentation and local inference"); intended_use_type: zero-shot forecasting ("zero-shot forecasting") |
| Chronos datasets | Data | 2026-01-01 | open | intended_user: Researcher ("for your research"); intended_use_domain: Time series forecasting ("Time series datasets used for training and evaluation of the Chronos forecasting"); intended_use_type: Evaluation ("and evaluation"); intended_use_type: Training ("used for training"); risk_factor: Some datasets are extremely large ("some datasets, such as subsets of WeatherBench, are extremely large (~100GB)"); risk_factor: Training-corpus timestamps are dummy values unrelated to original data ("the timestamps contain dummy values that have no connection to the original data"); +2 more |
| Demand Forecasting Service | Software_Component | 2026-03-01 | open | has_function: Use AI Model ("use ai model"); has_function: View Record ("view record step") |
| Analyst 1 | Software_User | 2026-03-01 | open | software_user_role_type_of: analyst ("has the analyst role") |

### Northwind Sustainability Monitor

| Card | Type | Linked from | Linked until | Documented values (with quote) |
|---|---|---|---|---|
| Perch | AI_Model | 2026-03-01 | open | bias_type: Species-dependent model-score bias ("the precise scale and bias can change from one species to another"); intended_user: human annotators ("human-annotator-in-the-loop"); intended_use_domain: avian soundscapes ("species classification in avian soundscapes"); intended_use_domain: bioacoustics ("Perch is a bioacoustics model"); intended_use_domain: bioacoustics benchmarks ("bioacoustics benchmarks such as BirdSet and BEANS"); intended_use_domain: coral reefs ("event detection in coral reefs"); +15 more |
| Biodiversity Monitor | Software_Component | 2026-03-01 | open | has_function: Insert Record ("insert record step"); has_function: Use AI Model ("use ai model") |
| Sustainability Officer 1 | Software_User | 2026-03-01 | open | software_user_role_type_of: sustainability officer ("Sustainability Officer 1 has the sustainability officer role") |

### Northwind Warehouse Automation

| Card | Type | Linked from | Linked until | Documented values (with quote) |
|---|---|---|---|---|
| DeepSeek-V4: Towards Highly Efficient Million-Token Context Intelligence | AI_Model | 2026-04-01 | open | intended_use_type: agentic tasks ("bridges the gap with leading closed-source models on reasoning and agentic tasks"); intended_use_type: coding ("It achieves top-tier performance in coding benchmarks"); intended_use_type: interactive chat ("interactive chat demos"); intended_use_type: reasoning ("bridges the gap with leading closed-source models on reasoning and agentic tasks") |
| Segment Anything | AI_Model | 2026-03-01 | open | intended_user: Researcher ("If you use SAM or SA-1B in your research"); intended_use_domain: image segmentation ("Image Segmentation"); intended_use_domain: images ("Image"); intended_use_type: Research use ("If you use SAM or SA-1B in your research"); intended_use_type: mask generation for all objects in an image ("it can be used to generate masks for all objects in an image"); intended_use_type: object mask generation from prompts ("produces high quality object masks from input prompts such as points or boxes") |
| Gemini Robotics ER 2 | AI_Model | 2026-02-01 | open | intended_use_domain: Robotics ("for robotics"); intended_use_type: Agentic orchestration of robots ("agentic orchestration of robots"); intended_use_type: Calling tools to find information ("call tools like Google Search to find information"); intended_use_type: Calling user-defined functions ("any other user-defined function"); intended_use_type: Chatting with humans ("It allows robots to chat with humans"); intended_use_type: Extraction ("Extraction"); +16 more |
| Operations Report Writer | Software_Component | 2026-04-01 | open | has_function: Use AI Model ("use ai model"); has_function: View Record ("view record step"); has_function: Write report ("it writes the weekly warehouse operations report") |
| Picking Robot Controller | Software_Component | 2026-02-01 | open | has_function: Execute API ("execute api"); has_function: Use AI Model ("use ai model") |
| Shelf Image Inspector | Software_Component | 2026-03-01 | open | has_function: Change Status ("change status step"); has_function: Use AI Model ("use ai model") |
| Analyst 1 | Software_User | 2026-04-01 | open | software_user_role_type_of: analyst ("has the analyst role") |
| Warehouse Operator 1 | Software_User | 2026-02-01 | open | software_user_role_type_of: warehouse operator ("warehouse operator role") |

## Change history of system links

24 entries.

| When | System | Action | Card |
|---|---|---|---|
| 2026-12-02T16:09:47 | Northwind Customer Assistant | add link | hf_qwen3_0_6b |
| 2026-12-02T16:09:47 | Northwind Customer Assistant | add link | kaggle_llama_3_2 |
| 2026-12-02T16:09:48 | Northwind Customer Assistant | add link | hf_fineweb |
| 2026-12-02T16:09:49 | Northwind Customer Assistant | add link | customer_chat_service |
| 2026-12-02T16:09:49 | Northwind Customer Assistant | add link | ngc_audio2emotion |
| 2026-12-02T16:09:50 | Northwind Customer Assistant | add link | call_emotion_analyzer |
| 2026-12-02T16:09:50 | Northwind Customer Assistant | add link | hf_fleurs |
| 2026-12-02T16:09:51 | Northwind Customer Assistant | add link | support_agent_1 |
| 2026-12-02T16:09:52 | Northwind Customer Assistant | add link | customer_1 |
| 2026-12-02T16:09:53 | Northwind Forecasting | add link | hf_chronos_datasets |
| 2026-12-02T16:09:53 | Northwind Forecasting | add link | hf_chronos_2 |
| 2026-12-02T16:09:54 | Northwind Forecasting | add link | demand_forecasting_service |
| 2026-12-02T16:09:54 | Northwind Forecasting | add link | analyst_1 |
| 2026-12-02T16:09:55 | Northwind Sustainability Monitor | add link | kaggle_perch |
| 2026-12-02T16:09:56 | Northwind Sustainability Monitor | add link | biodiversity_monitor |
| 2026-12-02T16:09:57 | Northwind Sustainability Monitor | add link | sustainability_officer_1 |
| 2026-12-02T16:09:58 | Northwind Warehouse Automation | add link | mg_gemini_robotics_er_2 |
| 2026-12-02T16:09:58 | Northwind Warehouse Automation | add link | picking_robot_controller |
| 2026-12-02T16:09:59 | Northwind Warehouse Automation | add link | kaggle_segment_anything |
| 2026-12-02T16:09:59 | Northwind Warehouse Automation | add link | shelf_image_inspector |
| 2026-12-02T16:10:00 | Northwind Warehouse Automation | add link | hf_deepseek_v4_pro |
| 2026-12-02T16:10:01 | Northwind Warehouse Automation | add link | operations_report_writer |
| 2026-12-02T16:10:01 | Northwind Warehouse Automation | add link | warehouse_operator_1 |
| 2026-12-02T16:10:02 | Northwind Warehouse Automation | add link | analyst_1 |
