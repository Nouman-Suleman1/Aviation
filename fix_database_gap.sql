-- Model missing for table: authorization_oauthcode
-- Model missing for table: authorization_oauthaccesstoken
-- Model missing for table: django_comments
-- Model missing for table: django_comment_flags
-- Model missing for table: django_mailer_blacklist
-- Model missing for table: django_mailer_queuedmessage
-- Model missing for table: south_migrationhistory
-- Model missing for table: django_mailer_log
-- Model missing for table: django_mailer_message
-- Application: actstream
-- Model: Follow
ALTER TABLE "actstream_follow"
        ADD COLUMN "flag" varchar(255) NOT NULL;
ALTER TABLE "actstream_follow"
        ADD COLUMN "started" timestamp with time zone NOT NULL;
ALTER TABLE "actstream_follow"
        ADD CONSTRAINT "actstream_follow_user_id_content_type_id_ob_b3632d76_uniq" UNIQUE ("user_id", "content_type_id", "object_id", "flag");
CREATE INDEX "actstream_follow_object_id_d790e00d"
        ON "actstream_follow" ("object_id");
CREATE INDEX "actstream_follow_object_id_d790e00d_like"
        ON "actstream_follow" ("object_id" varchar_pattern_ops);
CREATE INDEX "actstream_follow_flag_0e741c24"
        ON "actstream_follow" ("flag");
CREATE INDEX "actstream_follow_flag_0e741c24_like"
        ON "actstream_follow" ("flag" varchar_pattern_ops);
CREATE INDEX "actstream_follow_started_254c63bd"
        ON "actstream_follow" ("started");
-- Model: Action
ALTER TABLE "actstream_action"
        DROP COLUMN "data";
CREATE INDEX "actstream_action_actor_object_id_72ef0cfa"
        ON "actstream_action" ("actor_object_id");
CREATE INDEX "actstream_action_actor_object_id_72ef0cfa_like"
        ON "actstream_action" ("actor_object_id" varchar_pattern_ops);
CREATE INDEX "actstream_action_verb_83f768b7"
        ON "actstream_action" ("verb");
CREATE INDEX "actstream_action_verb_83f768b7_like"
        ON "actstream_action" ("verb" varchar_pattern_ops);
CREATE INDEX "actstream_action_target_object_id_e080d801"
        ON "actstream_action" ("target_object_id");
CREATE INDEX "actstream_action_target_object_id_e080d801_like"
        ON "actstream_action" ("target_object_id" varchar_pattern_ops);
CREATE INDEX "actstream_action_action_object_object_id_6433bdf7"
        ON "actstream_action" ("action_object_object_id");
CREATE INDEX "actstream_action_action_object_object_id_6433bdf7_like"
        ON "actstream_action" ("action_object_object_id" varchar_pattern_ops);
CREATE INDEX "actstream_action_timestamp_a23fe3ae"
        ON "actstream_action" ("timestamp");
CREATE INDEX "actstream_action_public_ac0653e9"
        ON "actstream_action" ("public");
-- Application: auth
-- Model: Permission
ALTER TABLE "auth_permission"
        ADD CONSTRAINT "auth_permission_content_type_id_codename_01ab375a_uniq" UNIQUE ("content_type_id", "codename");
ALTER TABLE "auth_permission"
        ALTER "name" TYPE varchar(255);
-- Model: Group_permissions
ALTER TABLE "auth_group_permissions"
        ADD CONSTRAINT "auth_group_permissions_group_id_permission_id_0cd325b0_uniq" UNIQUE ("group_id", "permission_id");
-- Model: Group
ALTER TABLE "auth_group"
        ADD CONSTRAINT "auth_group_name_a6ea08ec_uniq" UNIQUE ("name");
CREATE INDEX "auth_group_name_a6ea08ec_like"
        ON "auth_group" ("name" varchar_pattern_ops);
ALTER TABLE "auth_group"
        ALTER "name" TYPE varchar(150);
-- Model: User_groups
ALTER TABLE "auth_user_groups"
        ADD CONSTRAINT "auth_user_groups_user_id_group_id_94350c0c_uniq" UNIQUE ("user_id", "group_id");
-- Model: User_user_permissions
ALTER TABLE "auth_user_user_permissions"
        ADD CONSTRAINT "auth_user_user_permissions_user_id_permission_id_14a6b632_uniq" UNIQUE ("user_id", "permission_id");
-- Model: User
ALTER TABLE "auth_user"
        ADD CONSTRAINT "auth_user_username_6821ab7c_uniq" UNIQUE ("username");
CREATE INDEX "auth_user_username_6821ab7c_like"
        ON "auth_user" ("username" varchar_pattern_ops);
ALTER TABLE "auth_user"
        ALTER "username" TYPE varchar(150);
ALTER TABLE "auth_user"
        ALTER "last_name" TYPE varchar(150);
ALTER TABLE "auth_user"
        ALTER "email" TYPE varchar(254);
-- Application: contenttypes
-- Model: ContentType
ALTER TABLE "django_content_type"
        DROP COLUMN "name";
ALTER TABLE "django_content_type"
        ADD CONSTRAINT "django_content_type_app_label_model_76bd3d3b_uniq" UNIQUE ("app_label", "model");
-- Application: sessions
-- Model: Session
CREATE INDEX "django_session_expire_date_a5c62663"
        ON "django_session" ("expire_date");
-- Application: sites
-- Model: Site
ALTER TABLE "django_site"
        ADD CONSTRAINT "django_site_domain_a2e37b91_uniq" UNIQUE ("domain");
CREATE INDEX "django_site_domain_a2e37b91_like"
        ON "django_site" ("domain" varchar_pattern_ops);
-- Application: easy_thumbnails
-- Model: Source
ALTER TABLE "easy_thumbnails_source"
        ADD CONSTRAINT "easy_thumbnails_source_storage_hash_name_481ce32d_uniq" UNIQUE ("storage_hash", "name");
CREATE INDEX "easy_thumbnails_source_storage_hash_946cbcc9"
        ON "easy_thumbnails_source" ("storage_hash");
CREATE INDEX "easy_thumbnails_source_storage_hash_946cbcc9_like"
        ON "easy_thumbnails_source" ("storage_hash" varchar_pattern_ops);
CREATE INDEX "easy_thumbnails_source_name_5fe0edc6"
        ON "easy_thumbnails_source" ("name");
CREATE INDEX "easy_thumbnails_source_name_5fe0edc6_like"
        ON "easy_thumbnails_source" ("name" varchar_pattern_ops);
-- Model: Thumbnail
ALTER TABLE "easy_thumbnails_thumbnail"
        ADD CONSTRAINT "easy_thumbnails_thumbnail_storage_hash_name_source_id_fb375270_uniq" UNIQUE ("storage_hash", "name", "source_id");
CREATE INDEX "easy_thumbnails_thumbnail_storage_hash_f1435f49"
        ON "easy_thumbnails_thumbnail" ("storage_hash");
CREATE INDEX "easy_thumbnails_thumbnail_storage_hash_f1435f49_like"
        ON "easy_thumbnails_thumbnail" ("storage_hash" varchar_pattern_ops);
CREATE INDEX "easy_thumbnails_thumbnail_name_b5882c31"
        ON "easy_thumbnails_thumbnail" ("name");
CREATE INDEX "easy_thumbnails_thumbnail_name_b5882c31_like"
        ON "easy_thumbnails_thumbnail" ("name" varchar_pattern_ops);
-- Model: ThumbnailDimensions
-- Table missing: easy_thumbnails_thumbnaildimensions
-- Application: account
-- Model: Client
ALTER TABLE "client_client"
        ADD CONSTRAINT "client_client_slug_9d364f57_uniq" UNIQUE ("slug");
CREATE INDEX "client_client_slug_9d364f57_like"
        ON "client_client" ("slug" varchar_pattern_ops);
CREATE INDEX "client_client_slug_9d364f57"
        ON "client_client" ("slug");
CREATE INDEX "client_client_slug_9d364f57_like"
        ON "client_client" ("slug" varchar_pattern_ops);
-- Model: ProfileClaim
ALTER TABLE "client_profileclaim"
        ADD CONSTRAINT "client_profileclaim_profile_id_8691d93d_uniq" UNIQUE ("profile_id");
-- Model: AuthToken
ALTER TABLE "client_authtoken"
        ADD CONSTRAINT "client_authtoken_profile_id_4fd7146e_uniq" UNIQUE ("profile_id");
ALTER TABLE "client_authtoken"
        ADD CONSTRAINT "client_authtoken_token_7501f285_uniq" UNIQUE ("token");
CREATE INDEX "client_authtoken_token_7501f285_like"
        ON "client_authtoken" ("token" varchar_pattern_ops);
CREATE INDEX "client_authtoken_token_7501f285"
        ON "client_authtoken" ("token");
CREATE INDEX "client_authtoken_token_7501f285_like"
        ON "client_authtoken" ("token" varchar_pattern_ops);
-- Model: ClientProfileRate
ALTER TABLE "client_clientprofilerate"
        ADD CONSTRAINT "client_clientprofilerate_client_profile_id_84dc65f7_uniq" UNIQUE ("client_profile_id");
-- Application: attachmentsform
-- Model: Placeholder
CREATE INDEX "attachmentsform_placeholder_key_42ca2824"
        ON "attachmentsform_placeholder" ("key");
CREATE INDEX "attachmentsform_placeholder_key_42ca2824_like"
        ON "attachmentsform_placeholder" ("key" varchar_pattern_ops);
-- Application: discussions
-- Model: Discussion
ALTER TABLE "discussions_discussion"
        ADD CONSTRAINT "discussions_discussion_path_13335611_uniq" UNIQUE ("path");
CREATE INDEX "discussions_discussion_path_13335611_like"
        ON "discussions_discussion" ("path" varchar_pattern_ops);
-- Application: expenses
-- Model: Expense_collaborators
ALTER TABLE "expenses_expense_collaborators"
        ADD CONSTRAINT "expenses_expense_collabora_expense_id_clientprofile_i_eec2a861_uniq" UNIQUE ("expense_id", "clientprofile_id");
-- Model: Expense
ALTER TABLE "expenses_expense"
        ADD CONSTRAINT "expenses_expense_id_external_id_24f87be9_uniq" UNIQUE ("id", "external_id");
ALTER TABLE "expenses_expense"
        ALTER "memorized_name" TYPE varchar(60);
-- Model: Payment
ALTER TABLE "expenses_payment"
        ADD CONSTRAINT "expenses_payment_transaction_id_8915ee3e_uniq" UNIQUE ("transaction_id");
-- Application: financial
-- Model: Account_categories
ALTER TABLE "financial_account_categories"
        ADD CONSTRAINT "financial_account_categories_account_id_category_id_4d5be141_uniq" UNIQUE ("account_id", "category_id");
-- Model: Account
CREATE INDEX "financial_account_account_type_51b72a62"
        ON "financial_account" ("account_type");
CREATE INDEX "financial_account_account_type_51b72a62_like"
        ON "financial_account" ("account_type" varchar_pattern_ops);
-- Model: Transaction_collaborators
ALTER TABLE "financial_transaction_collaborators"
        ADD CONSTRAINT "financial_transaction_coll_transaction_id_clientprofi_f5c4998a_uniq" UNIQUE ("transaction_id", "clientprofile_id");
-- Model: Transaction
CREATE INDEX "financial_transaction_amount_64397f30"
        ON "financial_transaction" ("amount");
CREATE INDEX "financial_transaction_transaction_type_0e1446d6"
        ON "financial_transaction" ("transaction_type");
CREATE INDEX "financial_transaction_transaction_type_0e1446d6_like"
        ON "financial_transaction" ("transaction_type" varchar_pattern_ops);
-- Model: LineItem
ALTER TABLE "financial_lineitem"
        ALTER COLUMN "last_modified" SET NOT NULL;
-- Application: identities
-- Model: Identity
ALTER TABLE "identities_identity"
        ADD CONSTRAINT "identities_identity_user_id_d097609e_uniq" UNIQUE ("user_id");
-- Application: invoices
-- Model: Invoice_collaborators
ALTER TABLE "invoices_invoice_collaborators"
        ADD CONSTRAINT "invoices_invoice_collabora_invoice_id_clientprofile_i_f1a92732_uniq" UNIQUE ("invoice_id", "clientprofile_id");
-- Model: Invoice
ALTER TABLE "invoices_invoice"
        ADD CONSTRAINT "invoices_invoice_view_key_cdd82f37_uniq" UNIQUE ("view_key");
CREATE INDEX "invoices_invoice_view_key_cdd82f37_like"
        ON "invoices_invoice" ("view_key" varchar_pattern_ops);
ALTER TABLE "invoices_invoice"
        ADD CONSTRAINT "invoices_invoice_client_id_number_df540313_uniq" UNIQUE ("client_id", "number");
ALTER TABLE "invoices_invoice"
        ALTER COLUMN "billing_from_id" SET NOT NULL;
-- Model: Collection
ALTER TABLE "invoices_collection"
        ADD CONSTRAINT "invoices_collection_transaction_id_9d55b070_uniq" UNIQUE ("transaction_id");
-- Application: location
-- Model: Country
ALTER TABLE "location_country"
        ADD CONSTRAINT "location_country_code_b42fb5e6_uniq" UNIQUE ("code");
CREATE INDEX "location_country_code_b42fb5e6_like"
        ON "location_country" ("code" varchar_pattern_ops);
ALTER TABLE "location_country"
        ADD CONSTRAINT "location_country_name_ad770dbf_uniq" UNIQUE ("name");
CREATE INDEX "location_country_name_ad770dbf_like"
        ON "location_country" ("name" varchar_pattern_ops);
CREATE INDEX "location_country_code_b42fb5e6"
        ON "location_country" ("code");
CREATE INDEX "location_country_code_b42fb5e6_like"
        ON "location_country" ("code" varchar_pattern_ops);
CREATE INDEX "location_country_name_ad770dbf"
        ON "location_country" ("name");
CREATE INDEX "location_country_name_ad770dbf_like"
        ON "location_country" ("name" varchar_pattern_ops);
-- Model: Region
ALTER TABLE "location_region"
        ADD CONSTRAINT "location_region_code_9ebbc93c_uniq" UNIQUE ("code");
CREATE INDEX "location_region_code_9ebbc93c_like"
        ON "location_region" ("code" varchar_pattern_ops);
CREATE INDEX "location_region_code_9ebbc93c"
        ON "location_region" ("code");
CREATE INDEX "location_region_code_9ebbc93c_like"
        ON "location_region" ("code" varchar_pattern_ops);
CREATE INDEX "location_region_local_code_5db734a2"
        ON "location_region" ("local_code");
CREATE INDEX "location_region_local_code_5db734a2_like"
        ON "location_region" ("local_code" varchar_pattern_ops);
CREATE INDEX "location_region_name_b0d376b2"
        ON "location_region" ("name");
CREATE INDEX "location_region_name_b0d376b2_like"
        ON "location_region" ("name" varchar_pattern_ops);
CREATE INDEX "location_region_continent_4c71669e"
        ON "location_region" ("continent");
CREATE INDEX "location_region_continent_4c71669e_like"
        ON "location_region" ("continent" varchar_pattern_ops);
-- Model: Location
CREATE INDEX "location_location_name_eb94456b"
        ON "location_location" ("name");
CREATE INDEX "location_location_name_eb94456b_like"
        ON "location_location" ("name" varchar_pattern_ops);
CREATE INDEX "location_location_main_code_4ea2b03b"
        ON "location_location" ("main_code");
CREATE INDEX "location_location_main_code_4ea2b03b_like"
        ON "location_location" ("main_code" varchar_pattern_ops);
CREATE INDEX "location_location_location_type_40c221aa"
        ON "location_location" ("location_type");
CREATE INDEX "location_location_source_667b7f67"
        ON "location_location" ("source");
CREATE INDEX "location_location_search_field_5d011012"
        ON "location_location" ("search_field");
CREATE INDEX "location_location_search_field_5d011012_like"
        ON "location_location" ("search_field" text_pattern_ops);
ALTER TABLE "location_location"
        ALTER COLUMN "tooltip" SET NOT NULL;
-- Application: notifications
-- Model: Message
CREATE INDEX "notifications_message_profile_id_889e6d1e"
        ON "notifications_message" ("profile_id");
-- Application: subscriptions
-- Model: Subscription
ALTER TABLE "subscriptions_subscription"
        ADD CONSTRAINT "subscriptions_subscription_client_id_157da55b_uniq" UNIQUE ("client_id");
-- Application: track
-- Model: Category_associated_categories
ALTER TABLE "track_category_associated_categories"
        ADD CONSTRAINT "track_category_associated__from_category_id_to_catego_4719cc00_uniq" UNIQUE ("from_category_id", "to_category_id");
-- Model: Category_assets
ALTER TABLE "track_category_assets"
        ADD CONSTRAINT "track_category_assets_from_category_id_to_category_id_0f5e0fdf_uniq" UNIQUE ("from_category_id", "to_category_id");
-- Model: Category
ALTER TABLE "track_category"
        ADD CONSTRAINT "track_category_slug_f2366450_uniq" UNIQUE ("slug");
CREATE INDEX "track_category_slug_f2366450_like"
        ON "track_category" ("slug" varchar_pattern_ops);
CREATE INDEX "track_category_slug_f2366450"
        ON "track_category" ("slug");
CREATE INDEX "track_category_slug_f2366450_like"
        ON "track_category" ("slug" varchar_pattern_ops);
-- Model: CategoryGroup_categories
ALTER TABLE "track_categorygroup_categories"
        ADD CONSTRAINT "track_categorygroup_catego_categorygroup_id_category__ac160cd6_uniq" UNIQUE ("categorygroup_id", "category_id");
-- Model: CategoryGroup
ALTER TABLE "track_categorygroup"
        ADD CONSTRAINT "track_categorygroup_name_5277a69a_uniq" UNIQUE ("name");
CREATE INDEX "track_categorygroup_name_5277a69a_like"
        ON "track_categorygroup" ("name" varchar_pattern_ops);
-- Model: TrackedObject_pilots
ALTER TABLE "track_trackedobject_pilots"
        ADD CONSTRAINT "track_trackedobject_pilots_trackedobject_id_clientpro_51bd9479_uniq" UNIQUE ("trackedobject_id", "clientprofile_id");
-- Model: TrackedObject_passengers
ALTER TABLE "track_trackedobject_passengers"
        ADD CONSTRAINT "track_trackedobject_passen_trackedobject_id_clientpro_1d3e79eb_uniq" UNIQUE ("trackedobject_id", "clientprofile_id");
-- Model: TrackedObject_collaborators
ALTER TABLE "track_trackedobject_collaborators"
        ADD CONSTRAINT "track_trackedobject_collab_trackedobject_id_clientpro_3bba66ec_uniq" UNIQUE ("trackedobject_id", "clientprofile_id");
-- Model: TrackedObject
CREATE INDEX "track_trackedobject_tracked_slug_f6a689b5"
        ON "track_trackedobject" ("tracked_slug");
CREATE INDEX "track_trackedobject_tracked_slug_f6a689b5_like"
        ON "track_trackedobject" ("tracked_slug" varchar_pattern_ops);
ALTER TABLE "track_trackedobject"
        ALTER COLUMN "last_modified" SET NOT NULL;
ALTER TABLE "track_trackedobject"
        ALTER COLUMN "code" SET NOT NULL;
