# Inventory and audit evidence (gemini-3.5-flash-lite)

## In use (checked 2026-12-08)

### Northwind Customer Assistant

| Card | Type | Documented values (with quote) |
|---|---|---|
| Llama 3.2 | AI_Model | bias_mitigation_type: safety mitigations ("We implemented the same set of safety mitigations as in Llama 3"); bias_type: biased responses to user prompts ("inaccurate, biased or other objectionable responses to user prompts"); intended_user: Developer ("Developers may fine-tune Llama 3.2 models for languages beyond these supported l"); intended_use_domain: agentic applications ("assistant-like chat and agentic applications like knowledge retrieval and summar"); intended_use_domain: assistant-like chat ("assistant-like chat and agentic applications like knowledge retrieval and summar"); intended_use_domain: commercial and research ("commercial and research use in multiple languages"); +35 more |
| Audio2Emotion (A2E) | AI_Model | bias_type: bias ("bias, explainability, safety and security, privacy in Model Card++ subcards"); intended_use_domain: Emotion Recognition ("Audio2Emotion (A2E): speech emotion recognition (SER) classifier embedded in the"); intended_use_type: converting speech audio into emotional states ("converting speech audio into emotional states that drive realistic 3D facial ani"); intended_use_type: driving realistic 3D facial animations ("converting speech audio into emotional states that drive realistic 3D facial ani"); misuse_type: emotion recognition ("not for the purpose of emotion recognition"); risk_factor: Privacy ("privacy"); +5 more |
| FineWeb | Data | bias_mitigation_type: filtering on the URL level to minimize NSFW and toxic content ("Efforts were made to minimize the amount of NSFW and toxic content present in th"); bias_type: harmful biases typically present in the web ("any harmful biases typically present in it may be reproduced on our dataset."); intended_user: Researcher ("research artifact on public data in the context of pretraining dataset for large"); intended_use_domain: large language model pretraining ("pretraining dataset for large language models"); intended_use_type: pretraining large language models ("pretraining dataset for large language models"); risk_factor: lack of prevalent code content ("As a consequence of some of the filtering steps applied, it is likely that code "); +7 more |
| FLEURS | Data | bias_type: missing languages ("the benchmark misses many languages that are all equally important."); intended_use_domain: machine translation ("FLoRes machine translation benchmark"); intended_use_domain: speech ("FLEURS: Few-shot Learning Evaluation of
Universal Representations of Speech"); intended_use_type: Automatic Speech Recognition ("Train your own CTC or Seq2Seq Automatic Speech Recognition models on FLEURS with"); intended_use_type: Language Identification ("Fine-tune your own Language Identification models on FLEURS with transformers - "); intended_use_type: Retrieval ("3. Retrieval") |
| Call Emotion Analyzer | Software_Component | has_function: Set Value ("performs a
set value step that stores the emotion label on the call record"); has_function: Use AI Model ("use ai model: it runs the Audio2Emotion model on recorded
customer service calls") |
| Customer Chat Service | Software_Component | has_function: Use AI Model ("use ai model"); has_function: View Record ("view record") |
| Customer 1 | Software_User | software_user_role_type_of: customer ("customer role") |
| Support Agent 1 | Software_User | software_user_role_type_of: support agent ("Support Agent 1 has the support agent role in the Northwind Retail software syst") |

### Northwind Forecasting

| Card | Type | Documented values (with quote) |
|---|---|---|
| Chronos-2 | AI_Model | intended_use_domain: time series ("Chronos-2 is a 120M-parameter, encoder-only time series foundation model for zer"); intended_use_type: batch inference ("Supports real-time, serverless, and batch inference out of the box."); intended_use_type: covariate-aware forecasting ("For more details (e.g. serverless endpoints, covariate-aware forecasting), see t"); intended_use_type: covariate-informed tasks ("It supports univariate, multivariate, and covariate-informed tasks within a sing"); intended_use_type: local inference ("For experimentation and local inference, you can use the inference package."); intended_use_type: multi-step-ahead quantile forecasting ("Chronos-2 produces multi-step-ahead quantile forecasts and uses a group attentio"); +7 more |
| Chronos datasets | Data | intended_use_type: evaluation of forecasting models ("Time series datasets used for training and evaluation of the Chronos forecasting"); intended_use_type: training of forecasting models ("Time series datasets used for training and evaluation of the Chronos forecasting") |
| Demand Forecasting Service | Software_Component | has_function: Use AI Model ("use ai model"); has_function: View Record ("view record") |
| Analyst 1 | Software_User | software_user_role_type_of: analyst ("Analyst 1 has the analyst role in the Northwind Retail software system.") |

### Northwind Sustainability Monitor

| Card | Type | Documented values (with quote) |
|---|---|---|
| Perch (google/bird-vocalization-classifier) | AI_Model | intended_use_domain: bioacoustics ("bioacoustics"); intended_use_type: call type and recognition ("call type and dialect recognition"); intended_use_type: detecting critically endangered birds ("detect critically endangered birds"); intended_use_type: dialect recognition ("call type and dialect recognition"); intended_use_type: estimating coral reef health ("estimating coral reef health"); intended_use_type: event detection in coral reefs ("event detection in coral reefs"); +7 more |
| Biodiversity Monitor | Software_Component | has_function: Use AI Model ("classifies bird vocalizations recorded by
microphones around the distribution ce") |
| Sustainability Officer 1 | Software_User | software_user_role_type_of: sustainability officer ("Sustainability Officer 1 has the sustainability officer role in the Northwind Re") |

### Northwind Warehouse Automation

| Card | Type | Documented values (with quote) |
|---|---|---|
| DeepSeek-V4: Towards Highly Efficient Million-Token Context Intelligence | AI_Model | nothing documented |
| Segment Anything | AI_Model | intended_user: Researcher ("If you use SAM or SA-1B in your research, please use the following BibTeX entry."); intended_use_domain: image ("Image Segmentation, Image"); intended_use_domain: image segmentation ("Image Segmentation, Image"); intended_use_type: generating masks for all objects in an image ("The Segment Anything Model (SAM) produces high quality object masks from input p"); intended_use_type: generating object masks from input prompts ("The Segment Anything Model (SAM) produces high quality object masks from input p") |
| Gemini Robotics ER 2 | AI_Model | intended_use_domain: robotics ("Gemini Robotics ER 2 is a vision-language model (VLMs) that lets robots perceive"); intended_use_type: chatting with humans ("It allows robots to chat with humans, understand the physical world, and plan mu"); intended_use_type: planning multi-step tasks ("It allows robots to chat with humans, understand the physical world, and plan mu"); intended_use_type: understanding the physical world ("It allows robots to chat with humans, understand the physical world, and plan mu"); risk_factor: Generative AI models making mistakes ("Generative AI models can make mistakes, and physical robots can cause damage."); risk_factor: physical robots causing damage ("Generative AI models can make mistakes, and physical robots can cause damage.") |
| Operations Report Writer | Software_Component | has_function: Use AI Model ("use ai model"); has_function: View Record ("view record") |
| Picking Robot Controller | Software_Component | has_function: Execute API ("performs an execute api
step that sends the planned steps to the robot control i"); has_function: Use AI Model ("plans the grasping and placing steps of the
warehouse picking robots with the Ge") |
| Shelf Image Inspector | Software_Component | has_function: Change Status ("change status"); has_function: Use AI Model ("use ai model") |
| Analyst 1 | Software_User | software_user_role_type_of: analyst ("Analyst 1 has the analyst role in the Northwind Retail software system.") |
| Warehouse Operator 1 | Software_User | software_user_role_type_of: warehouse operator ("Warehouse Operator 1 has the warehouse operator role in the Northwind Retail sof") |

