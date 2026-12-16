---
sidebar_position: 1
title: Database ERD
---

# Database ERD

:::info[Generated]
Generated from the live database catalog on 2026-12-11, schema version **V39** (`V39__failed_attempt`). 83 tables, 114 foreign keys. Regenerate with `scripts/erd/generate_erd.py` after a migration; do not edit by hand.
:::

How to read the diagrams:

- Each box is a table. **PK** marks the primary key, **FK** a foreign key.
- `||--o{` means one parent row has zero or more child rows; `||--o|` means zero or one.
  A `|o` end means the foreign key may be empty.
- Tables from another area are drawn as empty boxes so the links stay visible.
- Links to lookup tables (`ref.*_constant`) and the address tables are left out of the area diagrams
  to keep them readable; they are listed under each diagram and drawn in the last section.

The schema itself is owned by the `database` repo (Flyway migrations `V1`…). Tables live in Postgres schemas (`auth`, `form`, `agriculture`, …); the diagrams show table names only, which are unique across schemas.

## Accounts and access

Every person has one `auth.user_account`. Roles and permissions decide what they may do; profile tables (farmer, researcher, processor, hub collector) hang off `user_id`.

```mermaid
erDiagram
    user_account ||--o| farmer : "user_id"
    permission ||--o{ role_permission : "permission_id"
    role ||--o{ role_permission : "role_id"
    role ||--o{ user_role : "role_id"
    user_account ||--o{ user_role : "user_id"
    user_account ||--o| processor : "user_id"
    user_account ||--o| researcher : "user_id"
    user_account ||--o{ password_reset_code : "user_id"
    user_account ||--o| line_identity : "user_id"
    user_account ||--o{ line_link_code : "user_id"
    user_account ||--o{ refresh_token : "user_id"
    failed_attempt {
        uuid failed_attempt_id PK
        varchar kind
        varchar subject
        timestamp created_at
    }
    line_identity {
        uuid line_identity_id PK
        uuid user_id FK
        varchar line_user_id
        varchar display_name
        timestamp linked_at
    }
    line_link_code {
        uuid link_code_id PK
        uuid user_id FK
        varchar code
        timestamp expires_at
        timestamp used_at
    }
    password_reset_code {
        uuid password_reset_code_id PK
        uuid user_id FK
        varchar code_hash
        timestamp expires_at
        integer attempts
        timestamp used_at
        timestamp created_at
    }
    permission {
        uuid permission_id PK
        varchar permission_key
        varchar description
    }
    refresh_token {
        uuid refresh_token_id PK
        uuid user_id FK
        varchar token_hash
        timestamp expires_at
        timestamp used_at
        timestamp revoked_at
        timestamp created_at
    }
    role {
        uuid role_id PK
        varchar role_name
    }
    role_permission {
        uuid role_id PK,FK
        uuid permission_id PK,FK
    }
    sso_used_token {
        uuid jti PK
        timestamp used_at
        timestamp expires_at
    }
    user_account {
        uuid user_id PK
        varchar username
        varchar password_hash
        boolean is_password_reset
        boolean is_requires_password_reset
        timestamp created_at
        timestamp updated_at
        varchar email
    }
    user_role {
        uuid user_id PK,FK
        uuid role_id PK,FK
    }
    researcher {
        uuid user_id PK,FK
        varchar first_name
        varchar last_name
        varchar organization
    }
    farmer {
    }
    processor {
    }
```

| Table | Note | Lookups |
|---|---|---|
| `auth.failed_attempt` |  |  |
| `auth.line_identity` |  |  |
| `auth.line_link_code` |  |  |
| `auth.password_reset_code` |  |  |
| `auth.permission` |  |  |
| `auth.refresh_token` |  |  |
| `auth.role` |  |  |
| `auth.role_permission` |  |  |
| `auth.sso_used_token` |  |  |
| `auth.user_account` |  |  |
| `auth.user_role` |  |  |
| `research.researcher` |  |  |

## Forms and tasks

A researcher creates a `task` with one or more `task_form` versions. Forms are made of sections and questions. Farmers answer in `response` (one row per submission); researcher edits are kept in `response_correction_log`. `task_recurrence` creates the next task cycle.

```mermaid
erDiagram
    task ||--o{ assignment : "task_id"
    user_account ||--o{ assignment : "user_id"
    task ||--o{ task_form : "task_id"
    section ||--o{ question : "section_id"
    question ||--o{ question_visibility : "question_id"
    user_account ||--o{ response : "user_id"
    task_form ||--o{ section : "form_id"
    task ||--o{ response : "task_log_id"
    task_form |o--o{ response : "task_form_id"
    user_account ||--o{ diary_entry : "user_id"
    handler_registry |o--o{ handler_registry : "parent_handler"
    response ||--o{ response_correction_log : "response_id"
    user_account ||--o{ response_correction_log : "corrected_by"
    task ||--o| task_recurrence : "template_task_id"
    user_account ||--o{ task_recurrence : "created_by"
    task_recurrence |o--o{ task : "recurrence_id"
    task ||--o{ task_recipient : "task_id"
    role |o--o{ task_recipient : "role_id"
    user_account |o--o{ task_recipient : "user_id"
    assignment {
        uuid assignment_id PK
        uuid task_id FK
        uuid user_id FK
        varchar status
        timestamp started_at
        timestamp completed_at
    }
    diary_entry {
        uuid diary_entry_id PK
        uuid user_id FK
        date entry_date
        text diary_text
        timestamp created_at
        timestamp updated_at
    }
    field_dependency {
        varchar child_field PK
        varchar parent_field PK
        varchar link_table
        varchar link_column
        varchar label_th
    }
    field_validation_rule {
        varchar field_name PK
        jsonb validation_rule
    }
    handler_registry {
        varchar handler PK
        varchar schema_name
        varchar table_name
        varchar label_th
        varchar description_th
        varchar category
        varchar frequency
        varchar parent_handler FK
        varchar parent_field
        _varchar extra_required_fields
        integer sort_order
        boolean is_active
    }
    question {
        uuid question_id PK
        uuid section_id FK
        varchar label
        varchar description
        varchar input_type
        varchar field_name
        jsonb default_value
        integer sort_order
        boolean is_mandatory
        boolean is_active
        boolean carry_forward
    }
    question_visibility {
        uuid visibility_id PK
        uuid question_id FK
        varchar role
        uuid province_id FK
    }
    response {
        uuid response_id PK
        uuid task_log_id FK
        uuid user_id FK
        timestamp submitted_at
        jsonb answer
        varchar status
        uuid task_form_id FK
    }
    response_correction_log {
        uuid correction_log_id PK
        uuid response_id FK
        varchar field_name
        text old_value
        text new_value
        uuid corrected_by FK
        text reason
        timestamp corrected_at
    }
    section {
        uuid section_id PK
        uuid form_id FK
        varchar title
        varchar description
        integer sort_order
        boolean is_active
    }
    task {
        uuid task_id PK
        varchar title
        varchar description
        varchar task_type
        timestamp open_at
        timestamp close_at
        uuid recurrence_id FK
        date period_date
    }
    task_form {
        uuid form_id PK
        uuid task_id FK
        varchar title
        varchar description
        varchar content
        varchar handler
        boolean is_multiple_submit
        timestamp created_at
        integer version
        boolean is_active
    }
    task_recipient {
        uuid recipient_id PK
        uuid task_id FK
        varchar recipient_type
        uuid role_id FK
        uuid user_id FK
        timestamp created_at
    }
    task_recurrence {
        uuid recurrence_id PK
        uuid template_task_id FK
        varchar frequency
        _int2 weekdays
        date start_date
        date until_date
        boolean is_active
        uuid created_by FK
        timestamp created_at
    }
    role {
    }
    user_account {
    }
```

| Table | Note | Lookups |
|---|---|---|
| `form.assignment` |  |  |
| `form.diary_entry` |  |  |
| `form.field_dependency` |  |  |
| `form.field_validation_rule` |  |  |
| `form.handler_registry` |  |  |
| `form.question` |  |  |
| `form.question_visibility` |  | `province_id` → `ref.province_constant` |
| `form.response` |  |  |
| `form.response_correction_log` |  |  |
| `form.section` |  |  |
| `form.task` |  |  |
| `form.task_form` |  |  |
| `form.task_recipient` |  |  |
| `form.task_recurrence` |  |  |

## Chat and reminders

The LINE chatbot keeps one `conversation` per user and task while it asks questions, and stores each answer before the final `form.response` is written. Reminders are scheduled per task and logged when sent.

```mermaid
erDiagram
    user_account ||--o{ reminder_schedule : "created_by"
    user_account ||--o{ conversation : "user_id"
    task ||--o{ conversation : "task_id"
    task_form ||--o{ conversation : "task_form_id"
    question |o--o{ conversation : "current_question_id"
    conversation ||--o{ conversation_answer : "conversation_id"
    question ||--o{ conversation_answer : "question_id"
    task ||--o{ reminder_schedule : "task_id"
    user_account ||--o{ reminder_log : "user_id"
    task ||--o{ reminder_log : "task_id"
    reminder_schedule ||--o{ reminder_recipient : "schedule_id"
    role |o--o{ reminder_recipient : "role_id"
    user_account |o--o{ reminder_recipient : "user_id"
    conversation {
        uuid conversation_id PK
        uuid user_id FK
        uuid task_id FK
        uuid task_form_id FK
        varchar status
        uuid current_question_id FK
        jsonb parent_answer
        integer current_page
        timestamp created_at
        timestamp updated_at
    }
    conversation_answer {
        uuid conversation_answer_id PK
        uuid conversation_id FK
        uuid question_id FK
        jsonb answer
        varchar source
        timestamp created_at
        timestamp updated_at
    }
    reminder_log {
        uuid log_id PK
        uuid user_id FK
        uuid task_id FK
        timestamp sent_at
        varchar channel
        varchar status
    }
    reminder_recipient {
        uuid recipient_id PK
        uuid schedule_id FK
        varchar recipient_type
        uuid role_id FK
        uuid user_id FK
        timestamp created_at
    }
    reminder_schedule {
        uuid schedule_id PK
        uuid task_id FK
        varchar cadence
        time time_of_day
        boolean is_active
        uuid created_by FK
    }
    role {
    }
    user_account {
    }
    question {
    }
    task {
    }
    task_form {
    }
```

| Table | Note | Lookups |
|---|---|---|
| `chat.conversation` |  |  |
| `chat.conversation_answer` |  |  |
| `notify.reminder_log` |  |  |
| `notify.reminder_recipient` |  |  |
| `notify.reminder_schedule` |  |  |

## Farmers, farms and plots

A farmer can own several farms (`farmer_farm`), a farm has plots, and activities, costs and pest records are kept per farm or plot.

```mermaid
erDiagram
    farm ||--o{ farm_activity : "farm_id"
    plot |o--o{ farm_activity : "plot_id"
    farm |o--o{ farm_economic_eval : "farm_id"
    hub |o--o{ farm : "hub_id"
    farm ||--o{ farm_initial_cost : "farm_id"
    farm ||--o{ farm_pest_disease_record : "farm_id"
    plot |o--o{ farm_pest_disease_record : "plot_id"
    farm ||--o{ farmer_farm : "farm_id"
    farmer ||--o{ farmer_farm : "farmer_id"
    user_account ||--o| farmer : "user_id"
    plot ||--o{ plot_breed : "plot_id"
    farm ||--o{ plot : "farm_id"
    geo |o--o{ farm : "geo_id"
    farm_activity ||--o{ farm_activity_fertilizer : "farm_activity_id"
    farm_activity ||--o{ farm_activity_chemical : "farm_activity_id"
    farm ||--o{ loadtest_answers : "farm_id"
    farm {
        uuid farm_id PK
        varchar farm_name
        uuid hub_id FK
        uuid geo_id FK
        date found_date
        numeric total_area
        varchar address_detail
        uuid subdistrict_id FK
        uuid district_id FK
        uuid province_id FK
        varchar zip_code
        varchar contact_name
        varchar phone_number
        varchar line
        varchar facebook
        timestamp created_at
        timestamp updated_at
    }
    farm_activity {
        uuid farm_activity_id PK
        uuid farm_id FK
        uuid plot_id FK
        uuid farm_activity_type_id FK
        varchar description
        timestamp created_at
        timestamp updated_at
    }
    farm_activity_chemical {
        uuid farm_activity_id PK,FK
        uuid chem_bio_id PK,FK
        numeric amount
    }
    farm_activity_fertilizer {
        uuid farm_activity_id PK,FK
        uuid fertilizer_id PK,FK
    }
    farm_economic_eval {
        uuid eval_id PK
        uuid farm_id FK
        boolean is_naive_planter
        integer fertilizer_use_times_per_year
        numeric fertilizer_cost
        integer chem_bio_use_times_per_year
        numeric chem_bio_cost
        integer weeding_times_per_year
        boolean weeding_by_self
        numeric weeding_labor_cost
        integer pruning_times_per_year
        boolean pruning_by_self
        numeric pruning_labor_cost
        integer harvest_times_per_month
        boolean harvest_by_self
        numeric harvest_labor_cost
        numeric harvest_volume_kg_per_time
        numeric cocoa_price
        numeric electricity_cost
        numeric fuel_cost
        numeric other_expenses_cost
        timestamp created_at
        timestamp updated_at
    }
    farm_initial_cost {
        uuid farm_initial_cost_id PK
        uuid farm_id FK
        numeric plant_cost_per_tree
        uuid hole_filler_material_id FK
        numeric hole_filler_amount_g
        numeric hole_filler_cost
        boolean prep_area_by_self
        numeric prep_area_labor_cost
        boolean dig_hole_by_self
        numeric dig_hole_labor_cost
        boolean planting_by_self
        numeric planting_labor_cost
        numeric watering_system_cost
        timestamp created_at
        timestamp updated_at
    }
    farm_pest_disease_record {
        uuid pest_disease_record_id PK
        uuid farm_id FK
        uuid plot_id FK
        uuid pest_disease_id FK
        varchar management_method
        boolean is_quality_damage
        timestamp created_at
        timestamp updated_at
    }
    farmer {
        uuid user_id PK,FK
        varchar first_name
        varchar last_name
        varchar nickname
        date birth_date
        varchar nationality
        varchar ethnicity
        varchar religion
        varchar id_card_number
        varchar address_detail
        uuid subdistrict_id FK
        uuid district_id FK
        uuid province_id FK
        varchar zip_code
        varchar phone_number
        varchar line
        varchar facebook
        numeric salary_income
        integer family_member_count
        integer agri_worker_count
        date agri_experience
        timestamp created_at
        timestamp updated_at
    }
    farmer_farm {
        uuid farmer_farm_id PK
        uuid farmer_id FK
        uuid farm_id FK
    }
    loadtest_answers {
        uuid answer_id PK
        uuid farm_id FK
        numeric weight_kg
    }
    plot {
        uuid plot_id PK
        uuid farm_id FK
        varchar plot_name
        numeric total_area
        varchar land_ownership
        numeric cocoa_planted_area
        boolean has_chemical_use
        uuid land_type_id FK
        uuid soil_type_id FK
        uuid water_source_id FK
        uuid watering_system_id FK
        date found_date
        timestamp created_at
        timestamp updated_at
    }
    plot_breed {
        uuid plot_breed_id PK
        uuid plot_id FK
        uuid breed_id FK
        integer tree_count
        boolean is_primary_breed
    }
    user_account {
    }
    hub {
    }
    geo {
    }
```

| Table | Note | Lookups |
|---|---|---|
| `agriculture.farm` |  | `district_id` → `ref.district_constant`, `province_id` → `ref.province_constant`, `subdistrict_id` → `ref.subdistrict_constant` |
| `agriculture.farm_activity` |  | `farm_activity_type_id` → `ref.farm_activity_type_constant` |
| `agriculture.farm_activity_chemical` |  | `chem_bio_id` → `ref.chem_bio_constant` |
| `agriculture.farm_activity_fertilizer` |  | `fertilizer_id` → `ref.fertilizer_constant` |
| `agriculture.farm_economic_eval` |  |  |
| `agriculture.farm_initial_cost` |  | `hole_filler_material_id` → `ref.hole_filler_material_constant` |
| `agriculture.farm_pest_disease_record` |  | `pest_disease_id` → `ref.pest_disease_constant` |
| `agriculture.farmer` |  | `district_id` → `ref.district_constant`, `province_id` → `ref.province_constant`, `subdistrict_id` → `ref.subdistrict_constant` |
| `agriculture.farmer_farm` |  |  |
| `agriculture.loadtest_answers` | Not created by any migration: left over from load testing. Safe to drop once confirmed. |  |
| `agriculture.plot` |  | `land_type_id` → `ref.land_type_constant`, `soil_type_id` → `ref.soil_type_constant`, `water_source_id` → `ref.water_source_constant`, `watering_system_id` → `ref.watering_system_constant` |
| `agriculture.plot_breed` |  | `breed_id` → `ref.breed_constant` |

## Harvest and processing

Harvests are recorded per farm/plot and graded, then grouped into processing batches at a station (fermentation, drying, processing records).

```mermaid
erDiagram
    batch ||--o{ harvest_collection : "batch_id"
    harvest ||--o{ harvest_collection : "harvest_id"
    farm ||--o{ harvest : "farm_id"
    harvest ||--o{ harvest_grade_detail : "harvest_id"
    hub ||--o{ harvest : "hub_id"
    plot |o--o{ harvest : "plot_id"
    processing_station ||--o{ batch : "processing_station_id"
    batch ||--o| drying_batch : "batch_id"
    batch ||--o| fermentation_batch : "batch_id"
    hub |o--o{ hub_collector : "hub_id"
    processing_station ||--o{ processor_processing_station : "processing_station_id"
    processor ||--o{ processor_processing_station : "processor_id"
    batch |o--o{ processing_record : "batch_id"
    hub |o--o{ processing_station : "hub_id"
    user_account ||--o| processor : "user_id"
    geo |o--o{ hub : "geo_id"
    geo |o--o{ processing_station : "geo_id"
    harvest {
        uuid harvest_id PK
        uuid hub_id FK
        uuid farm_id FK
        uuid plot_id FK
        uuid tree_id
        timestamp harvest_date
        timestamp created_at
        timestamp updated_at
    }
    harvest_collection {
        uuid collection_id PK
        uuid harvest_id FK
        uuid batch_id FK
    }
    harvest_grade_detail {
        uuid harvest_id PK,FK
        varchar grade_code PK,FK
        numeric quantity_kg
        varchar description
        boolean is_clean
        boolean is_appropriate_size
        numeric weight_gram_per_pod
        boolean is_sprout
        boolean is_dry
        boolean is_shriveled
        varchar cut_test_result
        timestamp created_at
        timestamp updated_at
    }
    batch {
        uuid batch_id PK
        uuid processing_station_id FK
        varchar origin
        varchar notes
        numeric quantity_kg
        timestamp created_at
        timestamp updated_at
    }
    drying_batch {
        uuid batch_id PK,FK
        uuid drying_facility_type_id FK
        boolean has_air_flow
        integer fan_count
        numeric fan_power
        varchar notes
        timestamp started_at
        timestamp ends_at
    }
    fermentation_batch {
        uuid batch_id PK,FK
        uuid air_exposure_type_id FK
        uuid tank_material_id FK
        numeric tank_volume_liter
        varchar notes
        timestamp started_at
        timestamp ends_at
    }
    hub {
        uuid hub_id PK
        varchar hub_name
        uuid geo_id FK
        date found_date
        varchar address_detail
        uuid subdistrict_id FK
        uuid district_id FK
        uuid province_id FK
        varchar zip_code
        varchar contact_name
        varchar phone_number
        varchar line
        varchar facebook
        timestamp created_at
        timestamp updated_at
    }
    hub_collector {
        uuid user_id PK
        uuid hub_id FK
        varchar first_name
        varchar last_name
        varchar nickname
        date birthdate
        varchar id_card_number
        varchar phone_number
        varchar line
        varchar facebook
        timestamp created_at
        timestamp updated_at
        uuid subdistrict_id
        uuid district_id
        uuid province_id
        varchar zip_code
    }
    processing_record {
        uuid processing_record_id PK
        uuid batch_id FK
        uuid processing_activity_type_id FK
        numeric temp_outside
        numeric temp_inside
        numeric humi
        uuid weather_condition_id FK
        varchar bean_color_outside
        varchar bean_color_inside
        varchar smell
        timestamp recorded_at
    }
    processing_station {
        uuid processing_station_id PK
        varchar processing_station_name
        uuid hub_id FK
        uuid geo_id FK
        date found_date
        numeric processing_station_area
        varchar address_detail
        uuid subdistrict_id FK
        uuid district_id FK
        uuid province_id FK
        varchar zip_code
        varchar contact_name
        varchar phone_number
        varchar line
        varchar facebook
        timestamp created_at
        timestamp updated_at
    }
    processor {
        uuid user_id PK,FK
        varchar first_name
        varchar last_name
        varchar nickname
        date birth_date
        varchar id_card_number
        varchar address_detail
        uuid subdistrict_id FK
        uuid district_id FK
        uuid province_id FK
        varchar zip_code
        varchar phone_number
        varchar line
        varchar facebook
        timestamp created_at
        timestamp updated_at
    }
    processor_processing_station {
        uuid processor_processing_station_id PK
        uuid processor_id FK
        uuid processing_station_id FK
    }
    farm {
    }
    plot {
    }
    user_account {
    }
    geo {
    }
```

| Table | Note | Lookups |
|---|---|---|
| `collection.harvest` |  |  |
| `collection.harvest_collection` |  |  |
| `collection.harvest_grade_detail` |  | `grade_code` → `ref.grade_constant` |
| `processing.batch` |  |  |
| `processing.drying_batch` |  | `drying_facility_type_id` → `ref.drying_facility_constant` |
| `processing.fermentation_batch` |  | `air_exposure_type_id` → `ref.air_exposure_type_constant`, `tank_material_id` → `ref.tank_material_constant` |
| `processing.hub` |  | `district_id` → `ref.district_constant`, `province_id` → `ref.province_constant`, `subdistrict_id` → `ref.subdistrict_constant` |
| `processing.hub_collector` |  |  |
| `processing.processing_record` |  | `processing_activity_type_id` → `ref.processing_activity_type_constant`, `weather_condition_id` → `ref.weather_condition_constant` |
| `processing.processing_station` |  | `district_id` → `ref.district_constant`, `province_id` → `ref.province_constant`, `subdistrict_id` → `ref.subdistrict_constant` |
| `processing.processor` |  | `district_id` → `ref.district_constant`, `province_id` → `ref.province_constant`, `subdistrict_id` → `ref.subdistrict_constant` |
| `processing.processor_processing_station` |  |  |

## Reference data and storage

Lookup lists (`*_constant`) used by the dropdowns, the Thai address hierarchy province → district → subdistrict, uploaded files and farm geometry.

```mermaid
erDiagram
    province_constant ||--o{ district_constant : "province_id"
    farm ||--o| farm_constant : "farm_id"
    hub ||--o| hub_constant : "hub_id"
    plot ||--o| plot_constant : "plot_id"
    processing_station ||--o| processing_station_constant : "processing_station_id"
    district_constant ||--o{ subdistrict_constant : "district_id"
    user_account ||--o{ file : "uploaded_by"
    user_account ||--o{ geo : "uploaded_by"
    air_exposure_type_constant {
        uuid air_exposure_type_id PK
        varchar air_exposure_type_name
    }
    breed_constant {
        uuid breed_id PK
        varchar breed_name
    }
    chem_bio_constant {
        uuid chem_bio_id PK
        varchar chem_bio_name
        varchar description
    }
    district_constant {
        uuid district_id PK
        varchar district_name_th
        varchar district_name_en
        uuid province_id FK
        varchar description
    }
    drying_facility_constant {
        uuid drying_facility_type_id PK
        varchar drying_facility_type_name
    }
    farm_activity_type_constant {
        uuid farm_activity_type_id PK
        varchar farm_activity_type_name
    }
    farm_constant {
        uuid farm_id PK,FK
        varchar farm_name
    }
    fertilizer_application_stage_constant {
        uuid fertilizer_application_stage_id PK
        varchar fertilizer_application_stage_name_th
        varchar fertilizer_application_stage_name_en
        varchar fertilizer_application_stage_description
    }
    fertilizer_constant {
        uuid fertilizer_id PK
        varchar fertilizer_name
        varchar description
        boolean is_organic
    }
    grade_constant {
        uuid grade_id PK
        varchar grade_name
        boolean is_fail
    }
    hole_filler_material_constant {
        uuid hole_filler_material_id PK
        varchar hole_filler_material_name
    }
    hub_constant {
        uuid hub_id PK,FK
        varchar hub_name
    }
    land_type_constant {
        uuid land_type_id PK
        varchar land_type_name
    }
    location_type_constant {
        uuid location_type_id PK
        varchar location_type_name
    }
    pest_disease_constant {
        uuid pest_disease_id PK
        varchar pest_disease_name
        varchar type
        varchar description
    }
    plot_constant {
        uuid plot_id PK,FK
        varchar plot_name
    }
    processing_activity_type_constant {
        uuid processing_activity_type_id PK
        varchar processing_activity_type_name
    }
    processing_defect_constant {
        uuid processing_defect_id PK
        varchar processing_defect_name
    }
    processing_station_constant {
        uuid processing_station_id PK,FK
        varchar processing_station_name
    }
    province_constant {
        uuid province_id PK
        varchar province_name_th
        varchar province_name_en
        varchar description
    }
    soil_type_constant {
        uuid soil_type_id PK
        varchar soil_type_name
    }
    subdistrict_constant {
        uuid subdistrict_id PK
        varchar subdistrict_name_th
        varchar subdistrict_name_en
        uuid district_id FK
        varchar description
        varchar zipcode
    }
    tank_material_constant {
        uuid tank_material_id PK
        varchar tank_material_name
    }
    water_source_constant {
        uuid water_source_id PK
        varchar water_source_name
    }
    watering_system_constant {
        uuid watering_system_id PK
        varchar watering_system_name
    }
    weather_condition_constant {
        uuid weather_condition_id PK
        varchar weather_condition_name
    }
    file {
        uuid file_id PK
        varchar file_name
        varchar table_name
        uuid ref_id
        varchar code
        varchar original_name
        varchar file_extension
        varchar mime_type
        bigint file_size
        varchar storage_path
        varchar storage_provider
        varchar checksum
        integer version
        boolean is_public
        varchar status
        uuid uploaded_by FK
        timestamp created_at
    }
    geo {
        uuid geo_id PK
        uuid uploaded_by FK
        geometry geom
        varchar code
        varchar source_type
        float8 area_sq_m
        timestamptz created_at
        inet ip_address
    }
    farm {
    }
    plot {
    }
    user_account {
    }
    hub {
    }
    processing_station {
    }
```

| Table | Note | Lookups |
|---|---|---|
| `ref.air_exposure_type_constant` |  |  |
| `ref.breed_constant` |  |  |
| `ref.chem_bio_constant` |  |  |
| `ref.district_constant` |  |  |
| `ref.drying_facility_constant` |  |  |
| `ref.farm_activity_type_constant` |  |  |
| `ref.farm_constant` |  |  |
| `ref.fertilizer_application_stage_constant` |  |  |
| `ref.fertilizer_constant` |  |  |
| `ref.grade_constant` |  |  |
| `ref.hole_filler_material_constant` |  |  |
| `ref.hub_constant` |  |  |
| `ref.land_type_constant` |  |  |
| `ref.location_type_constant` |  |  |
| `ref.pest_disease_constant` |  |  |
| `ref.plot_constant` |  |  |
| `ref.processing_activity_type_constant` |  |  |
| `ref.processing_defect_constant` |  |  |
| `ref.processing_station_constant` |  |  |
| `ref.province_constant` |  |  |
| `ref.soil_type_constant` |  |  |
| `ref.subdistrict_constant` |  |  |
| `ref.tank_material_constant` |  |  |
| `ref.water_source_constant` |  |  |
| `ref.watering_system_constant` |  |  |
| `ref.weather_condition_constant` |  |  |
| `storage.file` |  |  |
| `storage.geo` |  |  |

