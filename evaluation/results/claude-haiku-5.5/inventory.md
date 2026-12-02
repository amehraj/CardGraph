# Inventory and audit evidence (claude-haiku-5.5)

## In use on 2026-03-01

### Northwind Customer Assistant

| Card | Type | Linked from | Linked until | Documented values (with quote) |
|---|---|---|---|---|
| Qwen3-0.6B | AI_Model | 2026-01-01 | 2026-05-01 | intended_user: Developer ("it is up to the developers to ensure that the best practice is followed"); intended_user: users providing prompts ("allows users to dynamically control the model's behavior when enable_thinking=Tr"); intended_use_domain: creative writing ("excelling in creative writing, role-playing, multi-turn dialogues, and instructi"); intended_use_domain: math and programming competitions ("such as those found in math and programming competitions"); intended_use_domain: mathematics ("surpassing previous QwQ (in thinking mode) and Qwen2.5 instruct models (in non-t"); intended_use_domain: multilingual language processing ("Support of 100+ languages and dialects with strong capabilities for multilingual"); +20 more |
| 🍷 FineWeb | Data | 2026-01-01 | open | bias_mitigation_type: URL-level filtering of NSFW and toxic content ("Efforts were made to minimize the amount of NSFW and toxic content present in th"); bias_mitigation_type: avoidance of gold-source similarity quality filtering ("We deliberately avoided using machine learning filtering methods that define tex"); bias_mitigation_type: avoidance of toxicity classifiers ("or toxicity classifiers as these methods have been known to disproportionately r"); bias_type: dialect disproportionate removal bias from quality classifiers ("these methods have been known to disproportionately remove content in specific d"); bias_type: harmful biases inherited from web data ("any harmful biases typically present in it may be reproduced on our dataset"); bias_type: over-classification of toxicity for social identities ("overclassify as toxic text related to specific social identities"); +22 more |
| Customer Chat Service | Software_Component | 2026-01-01 | open | has_function: Use AI Model ("This component's function is to use ai model"); has_function: View Record ("It also performs a view record step that reads
the customer's order history befo") |
| Customer 1 | Software_User | 2026-01-01 | open | software_user_role_type_of: customer ("Customer 1 has the customer role in the Northwind Retail software system.") |
| Support Agent 1 | Software_User | 2026-01-01 | open | software_user_role_type_of: support agent ("Support Agent 1 has the support agent role in the Northwind Retail software syst") |

### Northwind Forecasting

| Card | Type | Linked from | Linked until | Documented values (with quote) |
|---|---|---|---|---|
| Chronos-2 | AI_Model | 2026-01-01 | open | bias_mitigation_type: excluding test portions of datasets that overlap with evaluation benchmark from training data ("excluding test portion of datasets that overlap with GIFT-Eval"); bias_type: overlap between training data and evaluation benchmark (GIFT-Eval) addressed by excluding test portions ("excluding test portion of datasets that overlap with GIFT-Eval"); intended_user: Researcher ("If you find Chronos-2 useful for your research, please consider citing the assoc"); intended_user: experimenters ("For experimentation and local inference, you can use the inference package."); intended_user: production deployers ("For production use, we recommend deploying Chronos-2 to Amazon SageMaker."); intended_use_type: covariate-informed forecasting ("It supports univariate, multivariate, and covariate-informed tasks within a sing"); +11 more |
| Chronos datasets | Data | 2026-01-01 | open | intended_user: Researcher ("If you find these datasets useful for your research, please consider citing the "); intended_use_type: loading datasets via fev ("The recommended way to use these datasets is via https://github.com/autogluon/fe"); intended_use_type: loading datasets via the 🤗 datasets library ("Datasets can be loaded using the 🤗 datasets library"); intended_use_type: time series forecasting ("Time series datasets used for training and evaluation of the Chronos forecasting"); intended_use_type: training Chronos models with the TSMixup and KernelSynth training corpus ("The training corpus used for training the Chronos models can be loaded via the c"); intended_use_type: training and evaluation of Chronos forecasting models ("Time series datasets used for training and evaluation of the Chronos forecasting"); +1 more |
| Demand Forecasting Service | Software_Component | 2026-03-01 | open | has_function: Use AI Model ("it runs the Chronos-2
forecasting model to produce weekly sales forecasts"); has_function: View Record ("it performs a view record step that reads
the historical time series") |
| Analyst 1 | Software_User | 2026-03-01 | open | software_user_role_type_of: analyst ("Analyst 1 has the analyst role in the Northwind Retail software system.") |

### Northwind Sustainability Monitor

| Card | Type | Linked from | Linked until | Documented values (with quote) |
|---|---|---|---|---|
| Perch (google/bird-vocalization-classifier) | AI_Model | 2026-03-01 | open | bias_mitigation_type: Agile modelling with human-annotator-in-the-loop workflow ("we recommend using an agile modelling (human-annotator-in-the-loop) workflow"); bias_mitigation_type: Users tune detection thresholds with their own data ("we recommend that you use your own data to tune detection thresholds"); bias_type: Precise scale and bias of scores can change from one species to another ("the precise scale and bias can change from one species to another"); bias_type: Scores tend to look 'big' relative to binary cross entropy models ("the scores produced by the model tend to look 'big' relative to models trained w"); bias_type: Uncalibrated and possibly unreliable output logits for rare species ("the output logits for species are uncalibrated and possibly unreliable for rare "); intended_user: bioacoustics practitioners ("For most bioacoustics applications we recommend using an agile modelling (human-"); +22 more |
| Biodiversity Monitor | Software_Component | 2026-03-01 | open | has_function: Insert Record ("It also performs an insert record step that stores each detected species."); has_function: Use AI Model ("This component's function is to use ai model") |
| Sustainability Officer 1 | Software_User | 2026-03-01 | open | software_user_role_type_of: sustainability officer ("Sustainability Officer 1 has the sustainability officer role in the Northwind Re") |

### Northwind Warehouse Automation

| Card | Type | Linked from | Linked until | Documented values (with quote) |
|---|---|---|---|---|
| Segment Anything | AI_Model | 2026-03-01 | open | intended_use_domain: image segmentation ("Tags: Image Segmentation, Image"); intended_use_type: generating masks for all objects in an image ("it can be used to generate masks for all objects in an image"); intended_use_type: image segmentation ("Tags: Image Segmentation, Image"); intended_use_type: object mask generation from input prompts ("produces high quality object masks from input prompts such as points or boxes"); intended_use_type: promptable segmentation ("Segment Anything Model (SAM) is a promptable segmentation system"); intended_use_type: zero-shot segmentation of unfamiliar objects and images ("zero-shot generalization to unfamiliar objects and images, without the need for ") |
| Gemini Robotics ER 2 | AI_Model | 2026-02-01 | open | bias_mitigation_type: safety considerations for physical environment ("While Gemini Robotics ER was built with safety in mind, it is your responsibilit"); intended_user: developers using the Gen AI SDK ("Gemini Robotics ER 2 is also available through our Gen AI SDK that provides a un"); intended_user: users with Private Preview access ("This model is in Private Preview; contact your Google team to have your project "); intended_use_domain: robotics ("Gemini Robotics ER 2 is a vision-language model (VLMs) that lets robots perceive"); intended_use_type: agentic orchestration of robots ("agentic orchestration of robots (e.g. using VLAs)"); intended_use_type: calling tools such as Google Search ("natively call tools like Google Search to find information"); +13 more |
| Picking Robot Controller | Software_Component | 2026-02-01 | open | has_function: Execute API ("It also performs an execute api
step that sends the planned steps to the robot c"); has_function: Use AI Model ("This component's function is to use ai model") |
| Shelf Image Inspector | Software_Component | 2026-03-01 | open | has_function: Change Status ("performs a
change status step that marks a shelf position for restocking"); has_function: Use AI Model ("it segments camera images of warehouse shelves
with the Segment Anything model") |
| Warehouse Operator 1 | Software_User | 2026-02-01 | open | software_user_role_type_of: warehouse operator ("Warehouse Operator 1 has the warehouse operator role in the Northwind Retail sof") |

## In use on 2026-07-01

### Northwind Customer Assistant

| Card | Type | Linked from | Linked until | Documented values (with quote) |
|---|---|---|---|---|
| Llama 3.2 | AI_Model | 2026-05-01 | open | bias_mitigation_type: LLM-based classifiers for data quality control ("We’ve developed many large language model (LLM)-based classifiers that enable us"); bias_mitigation_type: adversarial evaluation datasets ("We built dedicated, adversarial evaluation datasets and evaluated systems compos"); bias_mitigation_type: adversarial red teaming ("We conducted recurring red teaming exercises with the goal of discovering risks "); bias_mitigation_type: borderline and adversarial prompts in safety data ("We included both borderline and adversarial prompts in our safety data strategy"); bias_mitigation_type: bug bounty and output reporting mechanism ("we put in place a set of resources including an output reporting mechanism and b"); bias_mitigation_type: cyber attack uplift and automation studies ("our cyber attack uplift study investigated whether LLMs can enhance human capabi"); +57 more |
| Audio2Emotion (A2E) | AI_Model | 2026-06-01 | open | bias_mitigation_type: Integration requires additional testing with use-case-specific data ("Integration requires additional testing with use-case-specific data (V-model)."); intended_use_domain: 3D facial animation ("drive realistic 3D facial animations within Audio2Face"); intended_use_domain: Emotion Recognition ("speech emotion recognition (SER) classifier"); intended_use_type: Emotion Classification ("speech emotion recognition (SER) classifier embedded in the Audio2Face-3D micros"); intended_use_type: converting speech audio into emotional states ("converting speech audio into emotional states that drive realistic 3D facial ani"); intended_use_type: driving realistic 3D facial animation ("that drive realistic 3D facial animations within Audio2Face"); +10 more |
| 🍷 FineWeb | Data | 2026-01-01 | open | bias_mitigation_type: URL-level filtering of NSFW and toxic content ("Efforts were made to minimize the amount of NSFW and toxic content present in th"); bias_mitigation_type: avoidance of gold-source similarity quality filtering ("We deliberately avoided using machine learning filtering methods that define tex"); bias_mitigation_type: avoidance of toxicity classifiers ("or toxicity classifiers as these methods have been known to disproportionately r"); bias_type: dialect disproportionate removal bias from quality classifiers ("these methods have been known to disproportionately remove content in specific d"); bias_type: harmful biases inherited from web data ("any harmful biases typically present in it may be reproduced on our dataset"); bias_type: over-classification of toxicity for social identities ("overclassify as toxic text related to specific social identities"); +22 more |
| FLEURS | Data | 2026-06-01 | open | bias_mitigation_type: stated goal of generalizing to all languages ("We believe technology built through FLEURS should generalize to all languages."); bias_type: language coverage gaps (many languages missing) ("the benchmark misses many languages that are all equally important"); bias_type: read-speech focus ("The dataset has a particular focus on read-speech because common evaluation benc"); bias_type: read-speech versus noisy-setting performance mismatch ("There is sometimes a known mismatch between performance obtained in a read-speec"); bias_type: unfair gender distribution of utterances ("Most datasets have a fair distribution of gender utterances"); intended_user: researchers and developers building speech models ("Train your own CTC or Seq2Seq Automatic Speech Recognition models on FLEURS with"); +13 more |
| Call Emotion Analyzer | Software_Component | 2026-06-01 | open | has_function: Set Value ("It also performs a
set value step that stores the emotion label on the call reco"); has_function: Use AI Model ("it runs the Audio2Emotion model on recorded
customer service calls") |
| Customer Chat Service | Software_Component | 2026-01-01 | open | has_function: Use AI Model ("This component's function is to use ai model"); has_function: View Record ("It also performs a view record step that reads
the customer's order history befo") |
| Customer 1 | Software_User | 2026-01-01 | open | software_user_role_type_of: customer ("Customer 1 has the customer role in the Northwind Retail software system.") |
| Support Agent 1 | Software_User | 2026-01-01 | open | software_user_role_type_of: support agent ("Support Agent 1 has the support agent role in the Northwind Retail software syst") |

### Northwind Forecasting

| Card | Type | Linked from | Linked until | Documented values (with quote) |
|---|---|---|---|---|
| Chronos-2 | AI_Model | 2026-01-01 | open | bias_mitigation_type: excluding test portions of datasets that overlap with evaluation benchmark from training data ("excluding test portion of datasets that overlap with GIFT-Eval"); bias_type: overlap between training data and evaluation benchmark (GIFT-Eval) addressed by excluding test portions ("excluding test portion of datasets that overlap with GIFT-Eval"); intended_user: Researcher ("If you find Chronos-2 useful for your research, please consider citing the assoc"); intended_user: experimenters ("For experimentation and local inference, you can use the inference package."); intended_user: production deployers ("For production use, we recommend deploying Chronos-2 to Amazon SageMaker."); intended_use_type: covariate-informed forecasting ("It supports univariate, multivariate, and covariate-informed tasks within a sing"); +11 more |
| Chronos datasets | Data | 2026-01-01 | open | intended_user: Researcher ("If you find these datasets useful for your research, please consider citing the "); intended_use_type: loading datasets via fev ("The recommended way to use these datasets is via https://github.com/autogluon/fe"); intended_use_type: loading datasets via the 🤗 datasets library ("Datasets can be loaded using the 🤗 datasets library"); intended_use_type: time series forecasting ("Time series datasets used for training and evaluation of the Chronos forecasting"); intended_use_type: training Chronos models with the TSMixup and KernelSynth training corpus ("The training corpus used for training the Chronos models can be loaded via the c"); intended_use_type: training and evaluation of Chronos forecasting models ("Time series datasets used for training and evaluation of the Chronos forecasting"); +1 more |
| Demand Forecasting Service | Software_Component | 2026-03-01 | open | has_function: Use AI Model ("it runs the Chronos-2
forecasting model to produce weekly sales forecasts"); has_function: View Record ("it performs a view record step that reads
the historical time series") |
| Analyst 1 | Software_User | 2026-03-01 | open | software_user_role_type_of: analyst ("Analyst 1 has the analyst role in the Northwind Retail software system.") |

### Northwind Sustainability Monitor

| Card | Type | Linked from | Linked until | Documented values (with quote) |
|---|---|---|---|---|
| Perch (google/bird-vocalization-classifier) | AI_Model | 2026-03-01 | open | bias_mitigation_type: Agile modelling with human-annotator-in-the-loop workflow ("we recommend using an agile modelling (human-annotator-in-the-loop) workflow"); bias_mitigation_type: Users tune detection thresholds with their own data ("we recommend that you use your own data to tune detection thresholds"); bias_type: Precise scale and bias of scores can change from one species to another ("the precise scale and bias can change from one species to another"); bias_type: Scores tend to look 'big' relative to binary cross entropy models ("the scores produced by the model tend to look 'big' relative to models trained w"); bias_type: Uncalibrated and possibly unreliable output logits for rare species ("the output logits for species are uncalibrated and possibly unreliable for rare "); intended_user: bioacoustics practitioners ("For most bioacoustics applications we recommend using an agile modelling (human-"); +22 more |
| Biodiversity Monitor | Software_Component | 2026-03-01 | open | has_function: Insert Record ("It also performs an insert record step that stores each detected species."); has_function: Use AI Model ("This component's function is to use ai model") |
| Sustainability Officer 1 | Software_User | 2026-03-01 | open | software_user_role_type_of: sustainability officer ("Sustainability Officer 1 has the sustainability officer role in the Northwind Re") |

### Northwind Warehouse Automation

| Card | Type | Linked from | Linked until | Documented values (with quote) |
|---|---|---|---|---|
| DeepSeek-V4 | AI_Model | 2026-04-01 | open | intended_use_type: agentic tasks ("significantly bridges the gap with leading closed-source models on reasoning and"); intended_use_type: coding ("It achieves top-tier performance in coding benchmarks"); intended_use_type: language modeling ("two strong Mixture-of-Experts (MoE) language models"); intended_use_type: local deployment ("For local deployment, we recommend setting the sampling parameters to temperatur"); intended_use_type: long-context processing ("both supporting a context length of one million tokens"); intended_use_type: reasoning tasks ("significantly bridges the gap with leading closed-source models on reasoning and") |
| Segment Anything | AI_Model | 2026-03-01 | open | intended_use_domain: image segmentation ("Tags: Image Segmentation, Image"); intended_use_type: generating masks for all objects in an image ("it can be used to generate masks for all objects in an image"); intended_use_type: image segmentation ("Tags: Image Segmentation, Image"); intended_use_type: object mask generation from input prompts ("produces high quality object masks from input prompts such as points or boxes"); intended_use_type: promptable segmentation ("Segment Anything Model (SAM) is a promptable segmentation system"); intended_use_type: zero-shot segmentation of unfamiliar objects and images ("zero-shot generalization to unfamiliar objects and images, without the need for ") |
| Gemini Robotics ER 2 | AI_Model | 2026-02-01 | open | bias_mitigation_type: safety considerations for physical environment ("While Gemini Robotics ER was built with safety in mind, it is your responsibilit"); intended_user: developers using the Gen AI SDK ("Gemini Robotics ER 2 is also available through our Gen AI SDK that provides a un"); intended_user: users with Private Preview access ("This model is in Private Preview; contact your Google team to have your project "); intended_use_domain: robotics ("Gemini Robotics ER 2 is a vision-language model (VLMs) that lets robots perceive"); intended_use_type: agentic orchestration of robots ("agentic orchestration of robots (e.g. using VLAs)"); intended_use_type: calling tools such as Google Search ("natively call tools like Google Search to find information"); +13 more |
| Operations Report Writer | Software_Component | 2026-04-01 | open | has_function: Use AI Model ("This component's function is to use ai model"); has_function: View Record ("it performs a view record step that reads the
week's picking and restocking reco") |
| Picking Robot Controller | Software_Component | 2026-02-01 | open | has_function: Execute API ("It also performs an execute api
step that sends the planned steps to the robot c"); has_function: Use AI Model ("This component's function is to use ai model") |
| Shelf Image Inspector | Software_Component | 2026-03-01 | open | has_function: Change Status ("performs a
change status step that marks a shelf position for restocking"); has_function: Use AI Model ("it segments camera images of warehouse shelves
with the Segment Anything model") |
| Analyst 1 | Software_User | 2026-04-01 | open | software_user_role_type_of: analyst ("Analyst 1 has the analyst role in the Northwind Retail software system.") |
| Warehouse Operator 1 | Software_User | 2026-02-01 | open | software_user_role_type_of: warehouse operator ("Warehouse Operator 1 has the warehouse operator role in the Northwind Retail sof") |

## Change history of system links

24 entries.

| When | System | Action | Card |
|---|---|---|---|
| 2026-12-02T16:38:48 | Northwind Customer Assistant | add link | hf_qwen3_0_6b |
| 2026-12-02T16:38:48 | Northwind Customer Assistant | add link | kaggle_llama_3_2 |
| 2026-12-02T16:38:49 | Northwind Customer Assistant | add link | hf_fineweb |
| 2026-12-02T16:38:50 | Northwind Customer Assistant | add link | customer_chat_service |
| 2026-12-02T16:38:50 | Northwind Customer Assistant | add link | ngc_audio2emotion |
| 2026-12-02T16:38:51 | Northwind Customer Assistant | add link | call_emotion_analyzer |
| 2026-12-02T16:38:52 | Northwind Customer Assistant | add link | hf_fleurs |
| 2026-12-02T16:38:52 | Northwind Customer Assistant | add link | support_agent_1 |
| 2026-12-02T16:38:53 | Northwind Customer Assistant | add link | customer_1 |
| 2026-12-02T16:38:54 | Northwind Forecasting | add link | hf_chronos_datasets |
| 2026-12-02T16:38:54 | Northwind Forecasting | add link | hf_chronos_2 |
| 2026-12-02T16:38:55 | Northwind Forecasting | add link | demand_forecasting_service |
| 2026-12-02T16:38:55 | Northwind Forecasting | add link | analyst_1 |
| 2026-12-02T16:38:56 | Northwind Sustainability Monitor | add link | kaggle_perch |
| 2026-12-02T16:38:57 | Northwind Sustainability Monitor | add link | biodiversity_monitor |
| 2026-12-02T16:38:58 | Northwind Sustainability Monitor | add link | sustainability_officer_1 |
| 2026-12-02T16:38:58 | Northwind Warehouse Automation | add link | mg_gemini_robotics_er_2 |
| 2026-12-02T16:38:59 | Northwind Warehouse Automation | add link | picking_robot_controller |
| 2026-12-02T16:39:00 | Northwind Warehouse Automation | add link | kaggle_segment_anything |
| 2026-12-02T16:39:00 | Northwind Warehouse Automation | add link | shelf_image_inspector |
| 2026-12-02T16:39:01 | Northwind Warehouse Automation | add link | hf_deepseek_v4_pro |
| 2026-12-02T16:39:02 | Northwind Warehouse Automation | add link | operations_report_writer |
| 2026-12-02T16:39:02 | Northwind Warehouse Automation | add link | warehouse_operator_1 |
| 2026-12-02T16:39:03 | Northwind Warehouse Automation | add link | analyst_1 |
