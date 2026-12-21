"""sales app — URL routes."""

from django.urls import path

from . import views

from . import api

app_name = "sales"

#profile
#employees

urlpatterns = [
    path("upload/", views.sales_upload_view, name="upload"),
    path("report/", views.sales_report_view, name="report"),
    path("export/", views.sales_export_view, name="export"),
    path("chain-report/", views.sales_chain_report_view, name="chain_report"),
    path("chain-report/options/", views.chain_filter_options_json, name="chain_filter_options"),
    path("distributor/upload/", views.distributor_upload_view, name="distributor_upload"),
    path("distributor/report/", views.distributor_report_view, name="distributor_report"),
    path("doctor/address-options/", views.doctor_address_options_json, name="doctor_address_options"),
    path("doctor/", views.doctor_entry_view, name="doctor_entry"),
    path("pharmacy/", views.pharmacy_entry_view, name="pharmacy_entry"),
    path("pharmacy/options/", views.pharmacy_options_json, name="pharmacy_options"),
    path("report-obs/", views.sales_report_obs_view, name="sales_report_obs"),
    path("1c-stock/", views.onec_stock_view, name="onec_stock"),
    path("pharm-managerial/", views.pharm_managerial_view, name="pharm_managerial"),
    path("doctor-managerial/", views.doctor_managerial_view, name="doctor_managerial"),
    path("api/onec/", api.onec_api, name="onec_api"),
    path("onec-react/", views.onec_react_view, name="onec_react"),
    path("api/doctor-managerial/", api.doctor_managerial_api, name="doctor_managerial_api"),
    path("api/doctor-managerial/export/", api.doctor_managerial_export_api, name="doctor_managerial_export_api"),
    path("api/pharm-managerial/", api.pharm_managerial_api, name="pharm_managerial_api"),
    path("api/pharm-managerial/export/", api.pharm_managerial_export_api, name="pharm_managerial_export_api"),
    # Territory manager dashboard (4 tablo + filtre + export). Yalniz
    # access_level.name == 'territory_manager' / is_staff erisir (view icinde gate).
    path("api/tm-dashboard/", api.territory_manager_dashboard_api, name="tm_dashboard_api"),
    path("api/tm-dashboard/export/region/", api.tm_dashboard_export_region_api, name="tm_dashboard_export_region_api"),
    path("api/tm-dashboard/export/medrep/", api.tm_dashboard_export_medrep_api, name="tm_dashboard_export_medrep_api"),
    path("api/tm-dashboard/export/activeness/", api.tm_dashboard_export_activeness_api, name="tm_dashboard_export_activeness_api"),
    path("api/tm-dashboard/export/category/", api.tm_dashboard_export_category_api, name="tm_dashboard_export_category_api"),
    path("api/pharmacy/", api.pharmacy_api, name="pharmacy_api"),
    path("api/pharmacy/export/", api.pharmacy_export_api, name="pharmacy_export_api"),
    path("api/doctor/export/", api.doctor_export_api, name="doctor_export_api"),
    path("api/pharmacy/filter-options/", api.pharmacy_filter_options_api, name="pharmacy_filter_options_api"),
    path("api/doctor/", api.doctor_api, name="doctor_api"),
    path("api/chain-report/", api.chain_report_api, name="chain_report_api"),
    path("api/chain-report/export/", api.chain_report_export_api, name="chain_report_export_api"),
    path("api/sales-obs/", api.sales_obs_api, name="sales_obs_api"),
    path("api/sales-obs/export/", api.sales_obs_export_api, name="sales_obs_export_api"),
    path("api/dashboard/", api.dashboard_api, name="dashboard_api"), 
    path("api/dashboard/", api.dashboard_api, name="dashboard_api"),
    path("api/sales-obs/", api.sales_obs_api, name="sales_obs_api"), #
    path("api/faq/", api.faq_api, name="faq_api"),
    path("api/faq/document/<int:doc_id>/", api.faq_document_api, name="faq_document_api"),
    path("api/sales-upload/options/", api.sales_upload_options_api, name="sales_upload_options_api"),
    path("api/sales-upload/preview/", api.sales_upload_preview_api, name="sales_upload_preview_api"),
    path("api/sales-upload/save/", api.sales_upload_save_api, name="sales_upload_save_api"),
    path("api/csrf/", api.csrf_api, name="csrf_api"),
    path("api/distributor-upload/options/", api.distributor_upload_options_api, name="distributor_upload_options_api"),
    path("api/distributor-upload/preview/", api.distributor_upload_preview_api, name="distributor_upload_preview_api"),
    path("api/distributor-upload/save/", api.distributor_upload_save_api, name="distributor_upload_save_api"),
    path("api/doctor/filter-options/", api.doctor_filter_options_api, name="doctor_filter_options_api"),
    path("api/me/", api.me_api, name="_me_api"), 
    path("api/chain-report/filter-options/",api.chain_report_filter_options_api , name="chain_report_filter_options_api"),
    path("api/sales-obs/filter-options/", api.sales_obs_filter_options_api, name="sales_obs_filter_options_api"),
    path("api/profile/", api.profile_api, name="profile_api"),    
    path("api/employees/", api.employees_api, name="employees_api"),  
    path("api/country-options/", api.country_options_api, name="country_options_api"),    
    path("api/storage-options/", api.storage_options_api, name="storage_options_api"),
    path("api/depo-upload/preview/", api.depo_upload_preview_api, name="depo_upload_preview_api"),        
    path("api/depo-upload/save/", api.depo_upload_save_api, name="depo_upload_save_api"),
    path("api/depo-upload/page/", api.depo_upload_page_api, name="depo_upload_page_api"),    
    path("api/pharmacy-upload/preview/", api.pharmacy_upload_preview_api, name="pharmacy_upload_preview_api"),
    path("api/pharmacy-upload/sheets/", api.pharmacy_sheet_names_api, name="pharmacy_sheet_names_api"),
    path("api/pharmacy-upload/page/", api.pharmacy_upload_page_api, name="pharmacy_upload_page_api"),
    path("api/pharmacy-upload/save/", api.pharmacy_upload_save_api, name="pharmacy_upload_save_api"),
    path("api/pharmacy-upload/chains/", api.pharmacy_chains_api, name="pharmacy_chains_api"),    
    path("api/version/", api.version_api, name="version_api"),
    path("api/doctor/create/", api.doctor_create_api, name="doctor_create_api"),
    path("api/doctor/update/", api.doctor_update_api, name="doctor_update_api"),
    path("api/doctor/delete/", api.doctor_delete_api, name="doctor_delete_api"),
    path("api/doctor/detail/", api.doctor_detail_api, name="doctor_detail_api"), 
    path("api/doctor/geocode/", api.doctor_geocode_api, name="doctor_geocode_api"),    
    path("api/pharmacy/create/", api.pharmacy_create_api, name="pharmacy_create_api"),
    path("api/pharmacy/update/", api.pharmacy_update_api, name="pharmacy_update_api"),
    path("api/pharmacy/delete/", api.pharmacy_delete_api, name="pharmacy_delete_api"),
    path("api/pharmacy/detail/", api.pharmacy_detail_api, name="pharmacy_detail_api"),
    path("api/pharmacy/corner-log/", api.pharmacy_corner_log_api, name="pharmacy_corner_log_api"),
    path("api/pharmacy/promo/clear/", api.pharmacy_promo_clear_api, name="pharmacy_promo_clear_api"),
    path("api/pharmacy/equipment/save/", api.pharmacy_equipment_save_api, name="pharmacy_equipment_save_api"),
    path("api/pharmacy/equipment/update/", api.pharmacy_equipment_update_api, name="pharmacy_equipment_update_api"),
    path("api/pharmacy/equipment/delete/", api.pharmacy_equipment_delete_api, name="pharmacy_equipment_delete_api"),
    path("api/pharmacy/equipment/meta/", api.pharmacy_equipment_meta_api, name="pharmacy_equipment_meta_api"),
    path("api/pharmacy/equipment/subtypes/", api.pharmacy_equipment_subtypes_api, name="pharmacy_equipment_subtypes_api"),
    path("api/blob-selftest/", api.blob_selftest_api, name="blob_selftest_api"),
    path("api/doctor/bulk-save/", api.doctor_bulk_save_api, name="doctor_bulk_save_api"),      
    path("api/pharmacy/bulk-save/", api.pharmacy_bulk_save_api, name="pharmacy_bulk_save_api"),    
    path("api/distributor-report/", api.distributor_report_api, name="distributor_report_api"),
    path("api/distributor-report/export/", api.distributor_report_export_api, name="distributor_report_export_api"),
    path("api/chain-sales-report/", api.chain_sales_report_api, name="chain_sales_report_api"),
    path("api/chain-sales-report/export/", api.chain_sales_report_export_api, name="chain_sales_report_export_api"),
    path("api/security-dashboard/", api.security_dashboard_api, name="security_dashboard_api"),
]      



