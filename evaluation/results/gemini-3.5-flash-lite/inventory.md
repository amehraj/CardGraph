# Inventory and audit evidence (gemini-3.5-flash-lite)

## In use on 2026-03-01

### Northwind Customer Assistant

| Card | Type | Linked from | Linked until | Documented values (with quote) |
|---|---|---|---|---|
| Qwen3-0.6B | AI_Model | 2026-01-01 | 2026-05-01 | intended_user: Developer ("developers"); intended_use_domain: coding ("complex logical reasoning, math, and coding"); intended_use_domain: complex logical reasoning ("complex logical reasoning, math, and coding"); intended_use_domain: creative writing ("creative writing, role-playing, multi-turn dialogues, and instruction following"); intended_use_domain: instruction following ("creative writing, role-playing, multi-turn dialogues, and instruction following"); intended_use_domain: math ("complex logical reasoning, math, and coding"); +14 more |
| FineWeb | Data | 2026-01-01 | open | bias_mitigation_type: URL-level filtering for NSFW and toxic content ("employing filtering on the URL level."); bias_type: harmful biases typically present in the web ("harmful biases typically present in it may be reproduced on our dataset."); intended_user: Researcher ("research artifact on public data in the context of pretraining dataset for large"); intended_use_domain: large language model pretraining ("pretraining dataset for large language models"); intended_use_type: pretraining large language models ("pretraining dataset for large language models"); risk_factor: harmful biases present in the web ("As 🍷 FineWeb was sourced from the web as a whole, any harmful biases typically p"); +4 more |
| Customer Chat Service | Software_Component | 2026-01-01 | open | has_function: Use AI Model ("use ai model"); has_function: View Record ("view record") |
| Customer 1 | Software_User | 2026-01-01 | open | software_user_role_type_of: customer ("Customer 1 has the customer role in the Northwind Retail software system.") |
| Support Agent 1 | Software_User | 2026-01-01 | open | software_user_role_type_of: support agent ("Support Agent 1 has the support agent role in the Northwind Retail software syst") |

### Northwind Forecasting

| Card | Type | Linked from | Linked until | Documented values (with quote) |
|---|---|---|---|---|
| Chronos-2 | AI_Model | 2026-01-01 | open | intended_user: Researcher ("If you find Chronos-2 useful for your research, please consider citing the assoc"); intended_use_domain: time series forecasting ("Chronos-2 is a 120M-parameter, encoder-only time series foundation model for zer"); intended_use_type: covariate-informed tasks ("It supports univariate, multivariate, and covariate-informed tasks within a sing"); intended_use_type: multi-step-ahead quantile forecasting ("Chronos-2 produces multi-step-ahead quantile forecasts and uses a group attentio"); intended_use_type: multivariate tasks ("It supports univariate, multivariate, and covariate-informed tasks within a sing"); intended_use_type: univariate tasks ("It supports univariate, multivariate, and covariate-informed tasks within a sing"); +1 more |
| Chronos datasets | Data | 2026-01-01 | open | intended_use_type: evaluation of the Chronos forecasting models ("evaluation of the Chronos forecasting models") |
| Demand Forecasting Service | Software_Component | 2026-03-01 | open | has_function: Use AI Model ("use ai model"); has_function: View Record ("view record") |
| Analyst 1 | Software_User | 2026-03-01 | open | software_user_role_type_of: analyst ("Analyst 1 has the analyst role in the Northwind Retail software system.") |

### Northwind Sustainability Monitor

| Card | Type | Linked from | Linked until | Documented values (with quote) |
|---|---|---|---|---|
| Perch (google/bird-vocalization-classifier) | AI_Model | 2026-03-01 | open | intended_use_domain: bioacoustics ("It has been used to detect critically endangered birds and power audio search en"); intended_use_type: classify species ("Perch is a bioacoustics model trained to classify nearly 15,000 species and gene"); intended_use_type: detect critically endangered birds ("It has been used to detect critically endangered birds and power audio search en"); intended_use_type: generate audio embeddings ("Perch is a bioacoustics model trained to classify nearly 15,000 species and gene"); intended_use_type: power audio search engines ("It has been used to detect critically endangered birds and power audio search en"); risk_factor: possibly unreliable outputs for rare species ("output logits for species are uncalibrated and possibly unreliable for rare spec"); +2 more |
| Biodiversity Monitor | Software_Component | 2026-03-01 | open | has_function: Insert Record ("performs an insert record step that stores each detected species"); has_function: classify bird vocalizations ("classifies bird vocalizations recorded by
microphones around the distribution ce") |
| Sustainability Officer 1 | Software_User | 2026-03-01 | open | software_user_role_type_of: sustainability officer ("Sustainability Officer 1 has the sustainability officer role in the Northwind Re") |

### Northwind Warehouse Automation

| Card | Type | Linked from | Linked until | Documented values (with quote) |
|---|---|---|---|---|
| Segment Anything | AI_Model | 2026-03-01 | open | intended_user: Researcher ("If you use SAM or SA-1B in your research, please use the following BibTeX entry."); intended_use_domain: image ("Image Segmentation, Image"); intended_use_domain: image segmentation ("Image Segmentation, Image"); intended_use_type: generate masks for all objects in an image ("The Segment Anything Model (SAM) produces high quality object masks from input p"); intended_use_type: produce high quality object masks ("The Segment Anything Model (SAM) produces high quality object masks from input p") |
| Gemini Robotics ER 2 | AI_Model | 2026-02-01 | open | intended_use_domain: robotics ("Gemini Robotics ER 2 is a vision-language model (VLMs) that lets robots perceive"); intended_use_type: chatting with humans ("It allows robots to chat with humans, understand the physical world, and plan mu"); intended_use_type: planning multi-step tasks ("It allows robots to chat with humans, understand the physical world, and plan mu"); intended_use_type: understanding the physical world ("It allows robots to chat with humans, understand the physical world, and plan mu"); risk_factor: Generative AI models can make mistakes ("Generative AI models can make mistakes, and physical robots can cause damage."); risk_factor: physical robots can cause damage ("Generative AI models can make mistakes, and physical robots can cause damage.") |
| Picking Robot Controller | Software_Component | 2026-02-01 | open | nothing documented |
| Shelf Image Inspector | Software_Component | 2026-03-01 | open | has_function: Change Status ("change status step"); has_function: Use AI Model ("use ai model") |
| Warehouse Operator 1 | Software_User | 2026-02-01 | open | software_user_role_type_of: warehouse operator ("warehouse operator role") |

## In use on 2026-07-01

### Northwind Customer Assistant

| Card | Type | Linked from | Linked until | Documented values (with quote) |
|---|---|---|---|---|
| Llama 3.2 | AI_Model | 2026-05-01 | open | bias_mitigation_type: modifying safety data responses to follow tone guidelines ("We included both borderline and adversarial prompts in our safety data strategy,"); bias_mitigation_type: safety mitigations ("We implemented the same set of safety mitigations as in Llama 3"); bias_type: biased responses ("the model may in some instances produce inaccurate, biased or other objectionabl"); intended_user: Developer ("offer developers a readily available, safe, and powerful model"); intended_user: research community ("provide the research community with a valuable resource"); intended_use_domain: commercial and research ("commercial and research use in multiple languages"); +27 more |
| Audio2Emotion (A2E) | AI_Model | 2026-06-01 | open | bias_type: bias ("bias"); intended_use_domain: Emotion Recognition ("Audio2Emotion (A2E): speech emotion recognition (SER) classifier embedded in the"); intended_use_type: converting speech audio into emotional states ("converting speech audio into emotional states that drive realistic 3D facial ani"); intended_use_type: driving realistic 3D facial animations ("converting speech audio into emotional states that drive realistic 3D facial ani"); misuse_domain: Emotion Recognition ("emotion recognition"); misuse_type: emotion recognition ("not for the purpose of emotion recognition"); +6 more |
| FineWeb | Data | 2026-01-01 | open | bias_mitigation_type: URL-level filtering for NSFW and toxic content ("employing filtering on the URL level."); bias_type: harmful biases typically present in the web ("harmful biases typically present in it may be reproduced on our dataset."); intended_user: Researcher ("research artifact on public data in the context of pretraining dataset for large"); intended_use_domain: large language model pretraining ("pretraining dataset for large language models"); intended_use_type: pretraining large language models ("pretraining dataset for large language models"); risk_factor: harmful biases present in the web ("As 🍷 FineWeb was sourced from the web as a whole, any harmful biases typically p"); +4 more |
| FLEURS | Data | 2026-06-01 | open | bias_type: missing languages ("the benchmark misses many languages that are all equally important."); intended_use_domain: machine translation ("FLoRes machine translation benchmark"); intended_use_domain: speech ("FLEURS: Few-shot Learning Evaluation of
Universal Representations of Speech"); intended_use_type: Automatic Speech Recognition ("Train your own CTC or Seq2Seq Automatic Speech Recognition models on FLEURS with"); intended_use_type: Language Identification ("Fine-tune your own Language Identification models on FLEURS with transformers - "); intended_use_type: Retrieval ("3. Retrieval"); +1 more |
| Call Emotion Analyzer | Software_Component | 2026-06-01 | open | has_function: Set Value ("stores the emotion label on the call record"); has_function: Use AI Model ("use ai model") |
| Customer Chat Service | Software_Component | 2026-01-01 | open | has_function: Use AI Model ("use ai model"); has_function: View Record ("view record") |
| Customer 1 | Software_User | 2026-01-01 | open | software_user_role_type_of: customer ("Customer 1 has the customer role in the Northwind Retail software system.") |
| Support Agent 1 | Software_User | 2026-01-01 | open | software_user_role_type_of: support agent ("Support Agent 1 has the support agent role in the Northwind Retail software syst") |

### Northwind Forecasting

| Card | Type | Linked from | Linked until | Documented values (with quote) |
|---|---|---|---|---|
| Chronos-2 | AI_Model | 2026-01-01 | open | intended_user: Researcher ("If you find Chronos-2 useful for your research, please consider citing the assoc"); intended_use_domain: time series forecasting ("Chronos-2 is a 120M-parameter, encoder-only time series foundation model for zer"); intended_use_type: covariate-informed tasks ("It supports univariate, multivariate, and covariate-informed tasks within a sing"); intended_use_type: multi-step-ahead quantile forecasting ("Chronos-2 produces multi-step-ahead quantile forecasts and uses a group attentio"); intended_use_type: multivariate tasks ("It supports univariate, multivariate, and covariate-informed tasks within a sing"); intended_use_type: univariate tasks ("It supports univariate, multivariate, and covariate-informed tasks within a sing"); +1 more |
| Chronos datasets | Data | 2026-01-01 | open | intended_use_type: evaluation of the Chronos forecasting models ("evaluation of the Chronos forecasting models") |
| Demand Forecasting Service | Software_Component | 2026-03-01 | open | has_function: Use AI Model ("use ai model"); has_function: View Record ("view record") |
| Analyst 1 | Software_User | 2026-03-01 | open | software_user_role_type_of: analyst ("Analyst 1 has the analyst role in the Northwind Retail software system.") |

### Northwind Sustainability Monitor

| Card | Type | Linked from | Linked until | Documented values (with quote) |
|---|---|---|---|---|
| Perch (google/bird-vocalization-classifier) | AI_Model | 2026-03-01 | open | intended_use_domain: bioacoustics ("It has been used to detect critically endangered birds and power audio search en"); intended_use_type: classify species ("Perch is a bioacoustics model trained to classify nearly 15,000 species and gene"); intended_use_type: detect critically endangered birds ("It has been used to detect critically endangered birds and power audio search en"); intended_use_type: generate audio embeddings ("Perch is a bioacoustics model trained to classify nearly 15,000 species and gene"); intended_use_type: power audio search engines ("It has been used to detect critically endangered birds and power audio search en"); risk_factor: possibly unreliable outputs for rare species ("output logits for species are uncalibrated and possibly unreliable for rare spec"); +2 more |
| Biodiversity Monitor | Software_Component | 2026-03-01 | open | has_function: Insert Record ("performs an insert record step that stores each detected species"); has_function: classify bird vocalizations ("classifies bird vocalizations recorded by
microphones around the distribution ce") |
| Sustainability Officer 1 | Software_User | 2026-03-01 | open | software_user_role_type_of: sustainability officer ("Sustainability Officer 1 has the sustainability officer role in the Northwind Re") |

### Northwind Warehouse Automation

| Card | Type | Linked from | Linked until | Documented values (with quote) |
|---|---|---|---|---|
| DeepSeek-V4 | AI_Model | 2026-04-01 | open | nothing documented |
| Segment Anything | AI_Model | 2026-03-01 | open | intended_user: Researcher ("If you use SAM or SA-1B in your research, please use the following BibTeX entry."); intended_use_domain: image ("Image Segmentation, Image"); intended_use_domain: image segmentation ("Image Segmentation, Image"); intended_use_type: generate masks for all objects in an image ("The Segment Anything Model (SAM) produces high quality object masks from input p"); intended_use_type: produce high quality object masks ("The Segment Anything Model (SAM) produces high quality object masks from input p") |
| Gemini Robotics ER 2 | AI_Model | 2026-02-01 | open | intended_use_domain: robotics ("Gemini Robotics ER 2 is a vision-language model (VLMs) that lets robots perceive"); intended_use_type: chatting with humans ("It allows robots to chat with humans, understand the physical world, and plan mu"); intended_use_type: planning multi-step tasks ("It allows robots to chat with humans, understand the physical world, and plan mu"); intended_use_type: understanding the physical world ("It allows robots to chat with humans, understand the physical world, and plan mu"); risk_factor: Generative AI models can make mistakes ("Generative AI models can make mistakes, and physical robots can cause damage."); risk_factor: physical robots can cause damage ("Generative AI models can make mistakes, and physical robots can cause damage.") |
| Operations Report Writer | Software_Component | 2026-04-01 | open | has_function: Use AI Model ("use ai model"); has_function: View Record ("view record") |
| Picking Robot Controller | Software_Component | 2026-02-01 | open | nothing documented |
| Shelf Image Inspector | Software_Component | 2026-03-01 | open | has_function: Change Status ("change status step"); has_function: Use AI Model ("use ai model") |
| Analyst 1 | Software_User | 2026-04-01 | open | software_user_role_type_of: analyst ("Analyst 1 has the analyst role in the Northwind Retail software system.") |
| Warehouse Operator 1 | Software_User | 2026-02-01 | open | software_user_role_type_of: warehouse operator ("warehouse operator role") |

## Change history of system links

34 entries.

| When | System | Action | Card |
|---|---|---|---|
| 2026-11-30T09:33:42 | Northwind Customer Assistant | add link | hf_qwen3_0_6b |
| 2026-11-30T09:33:43 | Northwind Customer Assistant | add link | kaggle_llama_3_2 |
| 2026-11-30T09:33:43 | Northwind Customer Assistant | add link | hf_fineweb |
| 2026-11-30T09:33:44 | Northwind Customer Assistant | add link | customer_chat_service |
| 2026-11-30T09:33:44 | Northwind Customer Assistant | add link | ngc_audio2emotion |
| 2026-11-30T09:33:45 | Northwind Customer Assistant | add link | call_emotion_analyzer |
| 2026-11-30T09:33:46 | Northwind Customer Assistant | add link | support_agent_1 |
| 2026-11-30T09:33:46 | Northwind Customer Assistant | add link | customer_1 |
| 2026-11-30T09:33:47 | Northwind Forecasting | add link | hf_chronos_datasets |
| 2026-11-30T09:33:48 | Northwind Forecasting | add link | hf_chronos_2 |
| 2026-11-30T09:33:48 | Northwind Forecasting | add link | demand_forecasting_service |
| 2026-11-30T09:33:49 | Northwind Forecasting | add link | analyst_1 |
| 2026-11-30T09:33:49 | Northwind Sustainability Monitor | add link | kaggle_perch |
| 2026-11-30T09:33:50 | Northwind Sustainability Monitor | add link | biodiversity_monitor |
| 2026-11-30T09:33:51 | Northwind Sustainability Monitor | add link | sustainability_officer_1 |
| 2026-11-30T09:33:51 | Northwind Warehouse Automation | add link | mg_gemini_robotics_er_2 |
| 2026-11-30T09:33:52 | Northwind Warehouse Automation | add link | picking_robot_controller |
| 2026-11-30T09:33:52 | Northwind Warehouse Automation | add link | kaggle_segment_anything |
| 2026-11-30T09:33:53 | Northwind Warehouse Automation | add link | shelf_image_inspector |
| 2026-11-30T09:33:53 | Northwind Warehouse Automation | add link | hf_deepseek_v4_pro |
| 2026-11-30T09:33:54 | Northwind Warehouse Automation | add link | operations_report_writer |
| 2026-11-30T09:33:54 | Northwind Warehouse Automation | add link | warehouse_operator_1 |
| 2026-11-30T09:33:55 | Northwind Warehouse Automation | add link | analyst_1 |
| 2026-11-30T09:41:15 | Northwind Customer Assistant | remove link | call_emotion_analyzer |
| 2026-11-30T09:41:15 | Northwind Customer Assistant | remove link | customer_chat_service |
| 2026-11-30T09:41:15 | Northwind Customer Assistant | remove link | customer_1 |
| 2026-11-30T09:41:15 | Northwind Sustainability Monitor | remove link | biodiversity_monitor |
| 2026-11-30T09:41:16 | Northwind Warehouse Automation | remove link | picking_robot_controller |
| 2026-11-30T09:42:36 | Northwind Customer Assistant | add link | customer_chat_service |
| 2026-11-30T09:42:36 | Northwind Customer Assistant | add link | call_emotion_analyzer |
| 2026-11-30T09:42:37 | Northwind Customer Assistant | add link | customer_1 |
| 2026-11-30T09:42:38 | Northwind Sustainability Monitor | add link | biodiversity_monitor |
| 2026-11-30T09:42:40 | Northwind Warehouse Automation | add link | picking_robot_controller |
| 2026-11-30T10:59:59 | Northwind Customer Assistant | add link | hf_fleurs |
