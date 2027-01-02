# Apple TV Controller MCP tools

This file is generated: do not edit it. Change the tools next to their handlers and run `scripts/api_docs.sh`. Every route is in [api.md](api.md).

Every tool POST /mcp offers. Written by scripts/api_docs.sh from the registered tools; do not edit by hand. A key sees the tools its role allows (adminOnly ones need an admin key), and a tool whose feature is switched off answers like one that does not exist. route is the HTTP route the tool stands for, with the same rules; http_only are the routes a key may call that have no tool, and why.

|  |  |
|---|---|
| Endpoint | `POST /mcp` |
| Transport | Streamable HTTP, stateless: one JSON-RPC message per POST, a JSON reply |
| Auth | Authorization: Bearer <API key> |

| Tool | Route | Who | What |
|---|---|---|---|
| [`admin_cancel_login_link`](#admin_cancel_login_link) | [`POST /api/admin/users/{user_id}/cancel-login-link`](api.md#post-apiadminusersuser_idcancel-login-link) | admin keys | Stop an account's login link working (admin) |
| [`admin_cancel_login_link_bulk`](#admin_cancel_login_link_bulk) | [`POST /api/bulk/admin/users/cancel-login-link`](api.md#post-apibulkadminuserscancel-login-link) | admin keys | Stop an account's login link working, for many at once (admin) |
| [`admin_copy_user_data`](#admin_copy_user_data) | [`POST /api/admin/users/{user_id}/copy-from`](api.md#post-apiadminusersuser_idcopy-from) | admin keys | Copy another account's data into this one (admin) |
| [`admin_create_invite_link`](#admin_create_invite_link) | [`POST /api/admin/invite-links`](api.md#post-apiadmininvite-links) | admin keys | Create an invite link (admin) |
| [`admin_create_mirror`](#admin_create_mirror) | [`POST /api/admin/mirrors`](api.md#post-apiadminmirrors) | admin keys | Mirror one account's data into another (admin) |
| [`admin_create_user`](#admin_create_user) | [`POST /api/admin/users`](api.md#post-apiadminusers) | admin keys | Create an account (admin) |
| [`admin_create_view_link`](#admin_create_view_link) | [`POST /api/admin/users/{user_id}/view-links`](api.md#post-apiadminusersuser_idview-links) | admin keys | Make a view link to an account (admin) |
| [`admin_delete_invite_link`](#admin_delete_invite_link) | [`POST /api/admin/invite-links/{link_id}/delete`](api.md#post-apiadmininvite-linkslink_iddelete) | admin keys | Delete an invite link (admin) |
| [`admin_delete_invite_link_bulk`](#admin_delete_invite_link_bulk) | [`POST /api/bulk/admin/invite-links/delete`](api.md#post-apibulkadmininvite-linksdelete) | admin keys | Delete an invite link, for many at once (admin) |
| [`admin_delete_mirror`](#admin_delete_mirror) | [`POST /api/admin/mirrors/{mirror_id}/delete`](api.md#post-apiadminmirrorsmirror_iddelete) | admin keys | End a mirror (admin) |
| [`admin_delete_user`](#admin_delete_user) | [`POST /api/admin/users/{user_id}/delete`](api.md#post-apiadminusersuser_iddelete) | admin keys | Delete an account (admin) |
| [`admin_delete_user_bulk`](#admin_delete_user_bulk) | [`POST /api/bulk/admin/users/delete`](api.md#post-apibulkadminusersdelete) | admin keys | Delete an account, for many at once (admin) |
| [`admin_get_theme_defaults`](#admin_get_theme_defaults) | [`GET /api/admin/theme-defaults`](api.md#get-apiadmintheme-defaults) | admin keys | Default themes (admin) |
| [`admin_list_files`](#admin_list_files) | [`GET /api/admin/files`](api.md#get-apiadminfiles) | admin keys | List everyone's files (admin) |
| [`admin_list_invite_links`](#admin_list_invite_links) | [`GET /api/admin/invite-links`](api.md#get-apiadmininvite-links) | admin keys | List invite links (admin) |
| [`admin_list_mirrors`](#admin_list_mirrors) | [`GET /api/admin/mirrors`](api.md#get-apiadminmirrors) | admin keys | Mirrors between accounts (admin) |
| [`admin_list_user_sessions`](#admin_list_user_sessions) | [`GET /api/admin/users/{user_id}/sessions`](api.md#get-apiadminusersuser_idsessions) | admin keys | An account's signed-in devices (admin) |
| [`admin_list_users`](#admin_list_users) | [`GET /api/admin/users`](api.md#get-apiadminusers) | admin keys | List users (admin) |
| [`admin_list_view_links`](#admin_list_view_links) | [`GET /api/admin/users/{user_id}/view-links`](api.md#get-apiadminusersuser_idview-links) | admin keys | An account's view links (admin) |
| [`admin_reissue_login`](#admin_reissue_login) | [`POST /api/admin/users/{user_id}/reissue-login`](api.md#post-apiadminusersuser_idreissue-login) | admin keys | A new login link for an account (admin) |
| [`admin_rename_invite_link`](#admin_rename_invite_link) | [`POST /api/admin/invite-links/{link_id}/rename`](api.md#post-apiadmininvite-linkslink_idrename) | admin keys | Rename an invite link (admin) |
| [`admin_rename_user`](#admin_rename_user) | [`POST /api/admin/users/{user_id}/rename`](api.md#post-apiadminusersuser_idrename) | admin keys | Rename someone (admin) |
| [`admin_reset_two_factor`](#admin_reset_two_factor) | [`POST /api/admin/users/{user_id}/reset-two-factor`](api.md#post-apiadminusersuser_idreset-two-factor) | admin keys | Turn off an account's two-factor (admin) |
| [`admin_reset_two_factor_bulk`](#admin_reset_two_factor_bulk) | [`POST /api/bulk/admin/users/reset-two-factor`](api.md#post-apibulkadminusersreset-two-factor) | admin keys | Turn off an account's two-factor, for many at once (admin) |
| [`admin_restore_invite_link`](#admin_restore_invite_link) | [`POST /api/admin/invite-links/{link_id}/restore`](api.md#post-apiadmininvite-linkslink_idrestore) | admin keys | Undo deleting an invite link (admin) |
| [`admin_restore_invite_link_bulk`](#admin_restore_invite_link_bulk) | [`POST /api/bulk/admin/invite-links/restore`](api.md#post-apibulkadmininvite-linksrestore) | admin keys | Undo deleting an invite link, for many at once (admin) |
| [`admin_revoke_access`](#admin_revoke_access) | [`POST /api/admin/users/{user_id}/revoke-access`](api.md#post-apiadminusersuser_idrevoke-access) | admin keys | Revoke a user's access (admin) |
| [`admin_revoke_access_bulk`](#admin_revoke_access_bulk) | [`POST /api/bulk/admin/users/revoke-access`](api.md#post-apibulkadminusersrevoke-access) | admin keys | Revoke a user's access, for many at once (admin) |
| [`admin_revoke_invite_link`](#admin_revoke_invite_link) | [`POST /api/admin/invite-links/{link_id}/revoke`](api.md#post-apiadmininvite-linkslink_idrevoke) | admin keys | Switch off an invite link (admin) |
| [`admin_revoke_invite_link_bulk`](#admin_revoke_invite_link_bulk) | [`POST /api/bulk/admin/invite-links/revoke`](api.md#post-apibulkadmininvite-linksrevoke) | admin keys | Switch off an invite link, for many at once (admin) |
| [`admin_revoke_user_session`](#admin_revoke_user_session) | [`POST /api/admin/users/{user_id}/sessions/{session_id}/revoke`](api.md#post-apiadminusersuser_idsessionssession_idrevoke) | admin keys | Sign out one of an account's devices (admin) |
| [`admin_revoke_user_session_bulk`](#admin_revoke_user_session_bulk) | [`POST /api/bulk/admin/users/sessions/revoke`](api.md#post-apibulkadminuserssessionsrevoke) | admin keys | Sign out one of an account's devices, for many at once (admin) |
| [`admin_revoke_view_link`](#admin_revoke_view_link) | [`POST /api/admin/users/{user_id}/view-links/{link_id}/revoke`](api.md#post-apiadminusersuser_idview-linkslink_idrevoke) | admin keys | Stop an account's view link (admin) |
| [`admin_set_invite_link_limits`](#admin_set_invite_link_limits) | [`POST /api/admin/invite-links/{link_id}/limits`](api.md#post-apiadmininvite-linkslink_idlimits) | admin keys | Change an invite link's places and expiry (admin) |
| [`admin_set_theme_defaults`](#admin_set_theme_defaults) | [`POST /api/admin/theme-defaults`](api.md#post-apiadmintheme-defaults) | admin keys | Replace the default themes (admin) |
| [`admin_set_user_disabled`](#admin_set_user_disabled) | [`POST /api/admin/users/{user_id}/disabled`](api.md#post-apiadminusersuser_iddisabled) | admin keys | Disable or enable a user (admin) |
| [`admin_set_user_disabled_bulk`](#admin_set_user_disabled_bulk) | [`POST /api/bulk/admin/users/disabled`](api.md#post-apibulkadminusersdisabled) | admin keys | Disable or enable a user, for many at once (admin) |
| [`admin_set_user_expiry`](#admin_set_user_expiry) | [`POST /api/admin/users/{user_id}/expiry`](api.md#post-apiadminusersuser_idexpiry) | admin keys | Set when an account expires (admin) |
| [`admin_set_user_role`](#admin_set_user_role) | [`POST /api/admin/users/{user_id}/role`](api.md#post-apiadminusersuser_idrole) | admin keys | Change an account's role (admin) |
| [`admin_set_user_role_bulk`](#admin_set_user_role_bulk) | [`POST /api/bulk/admin/users/role`](api.md#post-apibulkadminusersrole) | admin keys | Change an account's role, for many at once (admin) |
| [`admin_set_user_theme`](#admin_set_user_theme) | [`POST /api/admin/users/{user_id}/theme`](api.md#post-apiadminusersuser_idtheme) | admin keys | Give an account a theme (admin) |
| [`admin_storage`](#admin_storage) | [`GET /api/admin/storage`](api.md#get-apiadminstorage) | admin keys | Storage for everyone (admin) |
| [`admin_switch_on_invite_link`](#admin_switch_on_invite_link) | [`POST /api/admin/invite-links/{link_id}/switch-on`](api.md#post-apiadmininvite-linkslink_idswitch-on) | admin keys | Switch an invite link back on (admin) |
| [`admin_switch_on_invite_link_bulk`](#admin_switch_on_invite_link_bulk) | [`POST /api/bulk/admin/invite-links/switch-on`](api.md#post-apibulkadmininvite-linksswitch-on) | admin keys | Switch an invite link back on, for many at once (admin) |
| [`admin_sync_mirror`](#admin_sync_mirror) | [`POST /api/admin/mirrors/{mirror_id}/sync`](api.md#post-apiadminmirrorsmirror_idsync) | admin keys | Bring a mirror up to date now (admin) |
| [`automation_create`](#automation_create) | [`POST /api/automations`](api.md#post-apiautomations) | any key | Make an automation |
| [`automation_delete`](#automation_delete) | [`POST /api/automations/{automation_id}/delete`](api.md#post-apiautomationsautomation_iddelete) | any key | Delete an automation |
| [`automation_restore`](#automation_restore) | [`POST /api/automations/{automation_id}/restore`](api.md#post-apiautomationsautomation_idrestore) | any key | Put back a deleted automation |
| [`automation_run`](#automation_run) | [`POST /api/automations/{automation_id}/run`](api.md#post-apiautomationsautomation_idrun) | any key | Try an automation now |
| [`automation_update`](#automation_update) | [`POST /api/automations/{automation_id}`](api.md#post-apiautomationsautomation_id) | any key | Change an automation |
| [`automations_list`](#automations_list) | [`GET /api/automations`](api.md#get-apiautomations) | any key | The automations |
| [`cancel_my_login_link`](#cancel_my_login_link) | [`POST /api/account/login-link/cancel`](api.md#post-apiaccountlogin-linkcancel) | any key | Stop your own login link working |
| [`create_my_login_link`](#create_my_login_link) | [`POST /api/account/login-link`](api.md#post-apiaccountlogin-link) | any key | A login link for yourself |
| [`device_add`](#device_add) | [`POST /api/devices`](api.md#post-apidevices) | any key | Add a device |
| [`device_apps`](#device_apps) | [`GET /api/devices/{device_id}/apps`](api.md#get-apidevicesdevice_idapps) | any key | The apps on an Apple TV |
| [`device_ask_siri`](#device_ask_siri) | [`POST /api/devices/{device_id}/siri`](api.md#post-apidevicesdevice_idsiri) | any key | Ask the Siri of an Apple TV |
| [`device_audio_languages`](#device_audio_languages) | [`GET /api/devices/{device_id}/audio-languages`](api.md#get-apidevicesdevice_idaudio-languages) | any key | The languages what plays can be heard in |
| [`device_captions`](#device_captions) | [`GET /api/devices/{device_id}/captions`](api.md#get-apidevicesdevice_idcaptions) | any key | Whether captions show |
| [`device_close_apps`](#device_close_apps) | [`POST /api/devices/{device_id}/close-apps`](api.md#post-apidevicesdevice_idclose-apps) | any key | Close every app on an Apple TV |
| [`device_forget`](#device_forget) | [`POST /api/devices/{device_id}/delete`](api.md#post-apidevicesdevice_iddelete) | any key | Forget a device |
| [`device_get`](#device_get) | [`GET /api/devices/{device_id}`](api.md#get-apidevicesdevice_id) | any key | One device |
| [`device_get_text`](#device_get_text) | [`GET /api/devices/{device_id}/text`](api.md#get-apidevicesdevice_idtext) | any key | What is typed in the open text field |
| [`device_launch`](#device_launch) | [`POST /api/devices/{device_id}/launch`](api.md#post-apidevicesdevice_idlaunch) | any key | Open an app or a link |
| [`device_pair_cancel`](#device_pair_cancel) | [`POST /api/devices/{device_id}/pair/cancel`](api.md#post-apidevicesdevice_idpaircancel) | any key | Stop pairing |
| [`device_pair_finish`](#device_pair_finish) | [`POST /api/devices/{device_id}/pair/finish`](api.md#post-apidevicesdevice_idpairfinish) | any key | Finish pairing with the PIN |
| [`device_pair_start`](#device_pair_start) | [`POST /api/devices/{device_id}/pair`](api.md#post-apidevicesdevice_idpair) | any key | Show a PIN on the device |
| [`device_press`](#device_press) | [`POST /api/devices/{device_id}/press`](api.md#post-apidevicesdevice_idpress) | any key | Press a button |
| [`device_queue`](#device_queue) | [`GET /api/devices/{device_id}/queue`](api.md#get-apidevicesdevice_idqueue) | any key | What plays next |
| [`device_rename`](#device_rename) | [`POST /api/devices/{device_id}/rename`](api.md#post-apidevicesdevice_idrename) | any key | Rename a device |
| [`device_restore`](#device_restore) | [`POST /api/devices/{device_id}/restore`](api.md#post-apidevicesdevice_idrestore) | any key | Put back a forgotten device |
| [`device_scan`](#device_scan) | [`POST /api/devices/{device_id}/scan`](api.md#post-apidevicesdevice_idscan) | any key | Fast forward or rewind |
| [`device_scene`](#device_scene) | [`GET /api/devices/{device_id}/scene`](api.md#get-apidevicesdevice_idscene) | any key | Who and which songs are in what plays |
| [`device_seek`](#device_seek) | [`POST /api/devices/{device_id}/seek`](api.md#post-apidevicesdevice_idseek) | any key | Go to a moment in what is playing |
| [`device_set_appearance`](#device_set_appearance) | [`POST /api/devices/{device_id}/appearance`](api.md#post-apidevicesdevice_idappearance) | any key | Light or dark mode |
| [`device_set_audio_language`](#device_set_audio_language) | [`POST /api/devices/{device_id}/audio-language`](api.md#post-apidevicesdevice_idaudio-language) | any key | Hear what plays in another language |
| [`device_set_captions`](#device_set_captions) | [`POST /api/devices/{device_id}/captions`](api.md#post-apidevicesdevice_idcaptions) | any key | Captions on, off or automatic |
| [`device_set_disney_profile`](#device_set_disney_profile) | [`POST /api/devices/{device_id}/disney-profile`](api.md#post-apidevicesdevice_iddisney-profile) | any key | Choose the Disney+ profile links use |
| [`device_set_enhance_dialogue`](#device_set_enhance_dialogue) | [`POST /api/devices/{device_id}/enhance-dialogue`](api.md#post-apidevicesdevice_idenhance-dialogue) | any key | Set Enhance Dialogue |
| [`device_set_favorites`](#device_set_favorites) | [`POST /api/devices/{device_id}/favorites`](api.md#post-apidevicesdevice_idfavorites) | any key | Choose the apps shown on the remote |
| [`device_set_noise_control`](#device_set_noise_control) | [`POST /api/devices/{device_id}/noise-control`](api.md#post-apidevicesdevice_idnoise-control) | any key | Noise control of the AirPods connected to it |
| [`device_set_power`](#device_set_power) | [`POST /api/devices/{device_id}/power`](api.md#post-apidevicesdevice_idpower) | any key | Switch it on or off |
| [`device_set_reduce_loud_sounds`](#device_set_reduce_loud_sounds) | [`POST /api/devices/{device_id}/reduce-loud-sounds`](api.md#post-apidevicesdevice_idreduce-loud-sounds) | any key | Reduce Loud Sounds on or off |
| [`device_set_shuffle`](#device_set_shuffle) | [`POST /api/devices/{device_id}/shuffle`](api.md#post-apidevicesdevice_idshuffle) | any key | Shuffle on or off |
| [`device_set_soft_sleep`](#device_set_soft_sleep) | [`POST /api/devices/{device_id}/soft-sleep`](api.md#post-apidevicesdevice_idsoft-sleep) | any key | Fade the sound at the end of the sleep timer |
| [`device_set_speakers`](#device_set_speakers) | [`POST /api/devices/{device_id}/speakers`](api.md#post-apidevicesdevice_idspeakers) | any key | Choose what an Apple TV plays through |
| [`device_set_volume`](#device_set_volume) | [`POST /api/devices/{device_id}/volume`](api.md#post-apidevicesdevice_idvolume) | any key | Set the volume |
| [`device_sleep_timer`](#device_sleep_timer) | [`POST /api/devices/{device_id}/sleep-timer`](api.md#post-apidevicesdevice_idsleep-timer) | any key | Switch it off in a while |
| [`device_speakers_list`](#device_speakers_list) | [`GET /api/devices/{device_id}/speakers`](api.md#get-apidevicesdevice_idspeakers) | any key | What an Apple TV can play through |
| [`device_type`](#device_type) | [`POST /api/devices/{device_id}/text`](api.md#post-apidevicesdevice_idtext) | any key | Type on the device |
| [`device_up_next`](#device_up_next) | [`GET /api/devices/{device_id}/up-next`](api.md#get-apidevicesdevice_idup-next) | any key | Up Next on an Apple TV |
| [`devices_found`](#devices_found) | [`GET /api/devices/found`](api.md#get-apidevicesfound) | any key | Devices on the network that are not added |
| [`devices_list`](#devices_list) | [`GET /api/devices`](api.md#get-apidevices) | any key | The devices and what they are doing |
| [`files_delete`](#files_delete) | [`POST /api/files/{file_id}/delete`](api.md#post-apifilesfile_iddelete) | any key | Delete a file |
| [`files_delete_bulk`](#files_delete_bulk) | [`POST /api/bulk/files/delete`](api.md#post-apibulkfilesdelete) | any key | Delete a file, for many at once |
| [`files_download_url`](#files_download_url) | [`GET /api/files/{file_id}/download`](api.md#get-apifilesfile_iddownload) | any key | Where to download a file |
| [`files_finish_upload`](#files_finish_upload) | [`POST /api/files/{file_id}/finish`](api.md#post-apifilesfile_idfinish) | any key | Finish an upload |
| [`files_get`](#files_get) | [`GET /api/files/{file_id}`](api.md#get-apifilesfile_id) | any key | One of your files |
| [`files_list`](#files_list) | [`GET /api/files`](api.md#get-apifiles) | any key | List your files |
| [`files_rename`](#files_rename) | [`POST /api/files/{file_id}/rename`](api.md#post-apifilesfile_idrename) | any key | Rename a file |
| [`files_restore`](#files_restore) | [`POST /api/files/{file_id}/restore`](api.md#post-apifilesfile_idrestore) | any key | Restore a deleted file |
| [`files_restore_bulk`](#files_restore_bulk) | [`POST /api/bulk/files/restore`](api.md#post-apibulkfilesrestore) | any key | Restore a deleted file, for many at once |
| [`files_start_upload`](#files_start_upload) | [`POST /api/files`](api.md#post-apifiles) | any key | Start uploading a file |
| [`headphones_add`](#headphones_add) | [`POST /api/headphones`](api.md#post-apiheadphones) | any key | Add headphones by address |
| [`headphones_connect`](#headphones_connect) | [`POST /api/headphones/{headphones_id}/connect`](api.md#post-apiheadphonesheadphones_idconnect) | any key | Connect headphones to an Apple TV |
| [`headphones_disconnect`](#headphones_disconnect) | [`POST /api/headphones/{headphones_id}/disconnect`](api.md#post-apiheadphonesheadphones_iddisconnect) | any key | Disconnect headphones from their Apple TV |
| [`headphones_forget`](#headphones_forget) | [`POST /api/headphones/{headphones_id}/delete`](api.md#post-apiheadphonesheadphones_iddelete) | any key | Forget headphones |
| [`headphones_list`](#headphones_list) | [`GET /api/headphones`](api.md#get-apiheadphones) | any key | The headphones |
| [`headphones_restore`](#headphones_restore) | [`POST /api/headphones/{headphones_id}/restore`](api.md#post-apiheadphonesheadphones_idrestore) | any key | Put back forgotten headphones |
| [`headphones_update`](#headphones_update) | [`POST /api/headphones/{headphones_id}`](api.md#post-apiheadphonesheadphones_id) | any key | Change what headphones do by themselves |
| [`history_delete`](#history_delete) | [`POST /api/history/{entry_id}/delete`](api.md#post-apihistoryentry_iddelete) | any key | Delete a history entry |
| [`history_delete_bulk`](#history_delete_bulk) | [`POST /api/bulk/history/delete`](api.md#post-apibulkhistorydelete) | any key | Delete a history entry, for many at once |
| [`history_list`](#history_list) | [`GET /api/history`](api.md#get-apihistory) | any key | What was watched and listened to |
| [`history_restore`](#history_restore) | [`POST /api/history/{entry_id}/restore`](api.md#post-apihistoryentry_idrestore) | any key | Put back a deleted history entry |
| [`history_restore_bulk`](#history_restore_bulk) | [`POST /api/bulk/history/restore`](api.md#post-apibulkhistoryrestore) | any key | Put back a deleted history entry, for many at once |
| [`label_my_session`](#label_my_session) | [`POST /api/account/sessions/{session_id}/label`](api.md#post-apiaccountsessionssession_idlabel) | any key | Name one of your devices |
| [`list_my_sessions`](#list_my_sessions) | [`GET /api/account/sessions`](api.md#get-apiaccountsessions) | any key | Your signed-in devices |
| [`list_team`](#list_team) | [`GET /api/team`](api.md#get-apiteam) | any key | List team |
| [`mint_api_key`](#mint_api_key) | [`POST /api/keys/self/mint`](api.md#post-apikeysselfmint) | any key | Make a short-lived key for an agent |
| [`my_storage`](#my_storage) | [`GET /api/account/storage`](api.md#get-apiaccountstorage) | any key | Your storage |
| [`rename_account`](#rename_account) | [`POST /api/account/rename`](api.md#post-apiaccountrename) | any key | Rename your account |
| [`revoke_my_other_sessions`](#revoke_my_other_sessions) | [`POST /api/account/sessions/revoke-others`](api.md#post-apiaccountsessionsrevoke-others) | any key | Sign out all your devices |
| [`revoke_my_session`](#revoke_my_session) | [`POST /api/account/sessions/{session_id}/revoke`](api.md#post-apiaccountsessionssession_idrevoke) | any key | Sign out one of your devices |
| [`revoke_my_session_bulk`](#revoke_my_session_bulk) | [`POST /api/bulk/account/sessions/revoke`](api.md#post-apibulkaccountsessionsrevoke) | any key | Sign out one of your devices, for many at once |
| [`scene_create`](#scene_create) | [`POST /api/scenes`](api.md#post-apiscenes) | any key | Make a scene |
| [`scene_delete`](#scene_delete) | [`POST /api/scenes/{scene_id}/delete`](api.md#post-apiscenesscene_iddelete) | any key | Delete a scene |
| [`scene_restore`](#scene_restore) | [`POST /api/scenes/{scene_id}/restore`](api.md#post-apiscenesscene_idrestore) | any key | Put back a deleted scene |
| [`scene_run`](#scene_run) | [`POST /api/scenes/{scene_id}/run`](api.md#post-apiscenesscene_idrun) | any key | Run a scene |
| [`scene_update`](#scene_update) | [`POST /api/scenes/{scene_id}`](api.md#post-apiscenesscene_id) | any key | Change a scene |
| [`scenes_list`](#scenes_list) | [`GET /api/scenes`](api.md#get-apiscenes) | any key | The scenes |
| [`schedule_create`](#schedule_create) | [`POST /api/schedules`](api.md#post-apischedules) | any key | Make a schedule |
| [`schedule_delete`](#schedule_delete) | [`POST /api/schedules/{schedule_id}/delete`](api.md#post-apischedulesschedule_iddelete) | any key | Delete a schedule |
| [`schedule_restore`](#schedule_restore) | [`POST /api/schedules/{schedule_id}/restore`](api.md#post-apischedulesschedule_idrestore) | any key | Put back a deleted schedule |
| [`schedule_update`](#schedule_update) | [`POST /api/schedules/{schedule_id}`](api.md#post-apischedulesschedule_id) | any key | Change a schedule |
| [`schedules_list`](#schedules_list) | [`GET /api/schedules`](api.md#get-apischedules) | any key | The schedules |
| [`set_default_device`](#set_default_device) | [`POST /api/account/default-device`](api.md#post-apiaccountdefault-device) | any key | Choose where your links start |
| [`set_shortcuts`](#set_shortcuts) | [`POST /api/account/shortcuts`](api.md#post-apiaccountshortcuts) | any key | Change your keyboard shortcuts |
| [`set_theme`](#set_theme) | [`POST /api/account/theme`](api.md#post-apiaccounttheme) | any key | Pick your theme |
| [`set_themes`](#set_themes) | [`POST /api/account/themes`](api.md#post-apiaccountthemes) | any key | Replace your own themes |
| [`tcm_films`](#tcm_films) | [`GET /api/tcm/films`](api.md#get-apitcmfilms) | any key | The films on Watch TCM now |
| [`whoami`](#whoami) | [`GET /api/me`](api.md#get-apime) | any key | Who am I |

## admin_cancel_login_link

Void an account's live login link without making a new one: a link that went somewhere it should not have. Devices it already signed in stay signed in; admin_revoke_access ends those too. Answers with removed: 0 or 1.

|  |  |
|---|---|
| Route | [`POST /api/admin/users/{user_id}/cancel-login-link`](api.md#post-apiadminusersuser_idcancel-login-link) |
| Read only | no |
| Destructive | yes |

**Arguments**

| Field | Type | Required | Limits | Description |
|---|---|---|---|---|
| `user_id` | integer | yes | at least 1 | The account's id, from GET /api/admin/users (admin_list_users over MCP). |

## admin_cancel_login_link_bulk

Runs admin_cancel_login_link once per item: items holds each call's arguments, shared the arguments they have in common (an item's own win). In order; one failing does not stop the rest, and the reply says how each went. At most 100 items.

|  |  |
|---|---|
| Route | [`POST /api/bulk/admin/users/cancel-login-link`](api.md#post-apibulkadminuserscancel-login-link) |
| Read only | no |
| Destructive | yes |

**Arguments**

| Field | Type | Required | Limits | Description |
|---|---|---|---|---|
| `items` | array of object | yes |  | One entry per thing to change: its id, and any field that differs from shared. |
| `items[].user_id` | integer | yes | at least 1 | The account's id, from GET /api/admin/users (admin_list_users over MCP). |
| `shared` | object | no |  | Fields every item gets, unless the item sets its own. |

## admin_copy_user_data

Copies what from_user_id made in the app (its themes and shortcuts, its files, and the app's own records) to user_id, as new records, in one step: all of it or none. Sessions, API keys, login and invite links, webhooks, the password, the PIN and two-factor are never copied. Themes and shortcuts are copied only to an account with none of its own. 409 when either account is the owner, an owner seat or a service account; the owner rule applies to both accounts. dry_run says what would be copied and writes nothing.

|  |  |
|---|---|
| Route | [`POST /api/admin/users/{user_id}/copy-from`](api.md#post-apiadminusersuser_idcopy-from) |
| Read only | no |
| Destructive | no |

**Arguments**

| Field | Type | Required | Limits | Description |
|---|---|---|---|---|
| `dry_run` | boolean | no |  | Say what would be copied, and write nothing. |
| `from_user_id` | integer | yes | at least 1 | The account whose data is copied. user_id, in the path, receives the copy. |
| `on_name_clash` | string | no | one of `suffix`, `merge`, `skip` | A record whose name the target already has: suffix (the default) copies it with " (from <source's name>)" added; merge puts its items into the target's record of that name where the part supports it, and is suffix elsewhere; skip leaves it out. |
| `user_id` | integer | yes | at least 1 | The account's id, from GET /api/admin/users (admin_list_users over MCP). |

## admin_create_invite_link

One link for a group: each person who opens it joins as a new account with role (user, the default, or viewer), up to max_uses people, for days days. Answers with join_url (shown only now) and the link's details. Revoking or deleting this API key switches the link off.

|  |  |
|---|---|
| Route | [`POST /api/admin/invite-links`](api.md#post-apiadmininvite-links) |
| Read only | no |
| Destructive | no |

**Arguments**

| Field | Type | Required | Limits | Description |
|---|---|---|---|---|
| `days` | integer | yes | 1 to 365 |  |
| `label` | string | yes | 1 to 80 characters |  |
| `max_uses` | integer | yes | 1 to 1000 |  |
| `role` | string | no | one of `user`, `viewer`; default `user` | The role each person who joins gets: user, or viewer (reads only). |

## admin_create_mirror

Copies what from_user_id makes in the app to to_user_id, and keeps the copies current: new records, changes and deletes follow within about a minute. two_way mirrors to_user_id's back as well; when a record changed on both sides, the later change wins. Records that arrived through a mirror are never mirrored onward. The parts are copy-from's (themes and shortcuts are not mirrored); the refusals are copy-from's, plus 409 when the two accounts already have a mirror. The first sync runs now, and the reply carries its report.

|  |  |
|---|---|
| Route | [`POST /api/admin/mirrors`](api.md#post-apiadminmirrors) |
| Read only | no |
| Destructive | no |

**Arguments**

| Field | Type | Required | Limits | Description |
|---|---|---|---|---|
| `from_user_id` | integer | yes | at least 1 | The account whose data is mirrored. |
| `on_name_clash` | string | no | one of `suffix`, `merge`, `skip` | A record whose name the other account already has: suffix (the default) copies it with " (from <name>)" added; skip leaves it out. merge is suffix here. |
| `to_user_id` | integer | yes | at least 1 | The account that receives the copies. |
| `two_way` | boolean | no |  | Mirror to_user_id's data back to from_user_id too. When a record changed on both sides, the later change wins. |

## admin_create_user

Make a new account and its first login link, to hand to the person. role is admin, user or viewer (reads only). account_expires_at, when given, is when the account stops working. Answers with user_id and the link. Answers with login_url (open it to sign in; it works once unless max_uses says otherwise), expires_at and max_uses. Any older link the account could still use stops working; its signed-in devices stay signed in. Revoking or deleting this API key voids the link while it is unused, and signs out every device it signed in.

|  |  |
|---|---|
| Route | [`POST /api/admin/users`](api.md#post-apiadminusers) |
| Read only | no |
| Destructive | no |

**Arguments**

| Field | Type | Required | Limits | Description |
|---|---|---|---|---|
| `account_expires_at` | string (date-time) or null | no |  | When the account stops working (RFC 3339). Left out: never. expires_in_minutes is the login link's expiry, not this. |
| `display_name` | string | yes | 1 to 80 characters |  |
| `expires_in_minutes` | integer or null | no | 0 to 525600 | 0 never expires. Default auth.login_token_ttl_seconds for a link that works once, auth.multi_use_login_token_ttl_seconds otherwise. |
| `kind` | string | no | one of `person`, `service`; default `person` | person, the default. service is refused (403 service_account): a service account is made by Connect on the owner's API keys screen. |
| `max_uses` | integer or null | no | 0 to 1000 | Sign-ins the link allows: 1-1000, or 0 for unlimited. Default 1. |
| `role` | string | yes | one of `admin`, `user`, `viewer` |  |

## admin_create_view_link

A link that shows the account to whoever opens it, read-only, with no sign-in: what the person sees, minus their sign-in settings. It lasts 7 days and any number of visits unless you say otherwise. The owner rule applies; an owner seat and a service account have none. The path is shown only now.

|  |  |
|---|---|
| Route | [`POST /api/admin/users/{user_id}/view-links`](api.md#post-apiadminusersuser_idview-links) |
| Read only | no |
| Destructive | no |

**Arguments**

| Field | Type | Required | Limits | Description |
|---|---|---|---|---|
| `auto_open` | boolean | no |  | Open the view as soon as the link is visited, without the visitor pressing Open view. Needs max_uses 0 (unlimited). Default false. |
| `expires_in_minutes` | integer or null | no | 0 to 525600 | 0 never expires. Default 10080 (7 days). |
| `label` | string | no | at most 80 characters | What the link is for, shown in the list of links. At most 80 characters. |
| `max_uses` | integer or null | no | 0 to 1000 | Visits the link allows: 1-1000, or 0 (the default) for unlimited. |
| `show_banner` | boolean | no |  | Show the visitor a banner saying whose account this is, read-only, with a Stop viewing button. Default false: the view is read-only either way, with nothing saying so. |
| `user_id` | integer | yes | at least 1 | The account's id, from GET /api/admin/users (admin_list_users over MCP). |

## admin_delete_invite_link

Take an invite link off the list and stop it working. The accounts it made stay. admin_restore_invite_link undoes it for a few minutes.

|  |  |
|---|---|
| Route | [`POST /api/admin/invite-links/{link_id}/delete`](api.md#post-apiadmininvite-linkslink_iddelete) |
| Read only | no |
| Destructive | yes |

**Arguments**

| Field | Type | Required | Limits | Description |
|---|---|---|---|---|
| `link_id` | string | yes |  | The link's id, from GET /api/admin/invite-links (admin_list_invite_links over MCP). |

## admin_delete_invite_link_bulk

Runs admin_delete_invite_link once per item: items holds each call's arguments, shared the arguments they have in common (an item's own win). In order; one failing does not stop the rest, and the reply says how each went. At most 100 items.

|  |  |
|---|---|
| Route | [`POST /api/bulk/admin/invite-links/delete`](api.md#post-apibulkadmininvite-linksdelete) |
| Read only | no |
| Destructive | yes |

**Arguments**

| Field | Type | Required | Limits | Description |
|---|---|---|---|---|
| `items` | array of object | yes |  | One entry per thing to change: its id, and any field that differs from shared. |
| `items[].link_id` | string | yes |  | The link's id, from GET /api/admin/invite-links (admin_list_invite_links over MCP). |
| `shared` | object | no |  | Fields every item gets, unless the item sets its own. |

## admin_delete_mirror

The mirror stops. Its copies stay, as ordinary records of the account they are in, unless remove_copies is true.

|  |  |
|---|---|
| Route | [`POST /api/admin/mirrors/{mirror_id}/delete`](api.md#post-apiadminmirrorsmirror_iddelete) |
| Read only | no |
| Destructive | yes |

**Arguments**

| Field | Type | Required | Limits | Description |
|---|---|---|---|---|
| `mirror_id` | integer | yes | at least 1 | The mirror's id, from GET /api/admin/mirrors (admin_list_mirrors over MCP). |
| `remove_copies` | boolean | no |  | Delete the copies the mirror made too. Without it they stay, as ordinary records of the account they are in. |

## admin_delete_user

Remove an account for good, with its sessions, login link and API keys. Cannot be undone: admin_set_user_disabled is the reversible version. Only the owner deletes an admin; nobody deletes the owner or themselves.

|  |  |
|---|---|
| Route | [`POST /api/admin/users/{user_id}/delete`](api.md#post-apiadminusersuser_iddelete) |
| Read only | no |
| Destructive | yes |

**Arguments**

| Field | Type | Required | Limits | Description |
|---|---|---|---|---|
| `moved` | boolean | no |  | true once the account moved to another instance and the import there answered: each kind of record then removes here what the move took along (AUTH-89). |
| `user_id` | integer | yes | at least 1 | The account's id, from GET /api/admin/users (admin_list_users over MCP). |

## admin_delete_user_bulk

Runs admin_delete_user once per item: items holds each call's arguments, shared the arguments they have in common (an item's own win). In order; one failing does not stop the rest, and the reply says how each went. At most 100 items.

|  |  |
|---|---|
| Route | [`POST /api/bulk/admin/users/delete`](api.md#post-apibulkadminusersdelete) |
| Read only | no |
| Destructive | yes |

**Arguments**

| Field | Type | Required | Limits | Description |
|---|---|---|---|---|
| `items` | array of object | yes |  | One entry per thing to change: its id, and any field that differs from shared. |
| `items[].moved` | boolean | no |  | true once the account moved to another instance and the import there answered: each kind of record then removes here what the move took along (AUTH-89). |
| `items[].user_id` | integer | yes | at least 1 | The account's id, from GET /api/admin/users (admin_list_users over MCP). |
| `shared` | object | no |  | Fields every item gets, unless the item sets its own. |
| `shared.moved` | boolean | no |  | true once the account moved to another instance and the import there answered: each kind of record then removes here what the move took along (AUTH-89). |

## admin_get_theme_defaults

The theme list everyone without their own list sees. themes is null while the built-in ones apply.

|  |  |
|---|---|
| Route | [`GET /api/admin/theme-defaults`](api.md#get-apiadmintheme-defaults) |
| Read only | yes |
| Destructive | no |

**Arguments**

| Field | Type | Required | Limits | Description |
|---|---|---|---|---|

## admin_list_files

Every account's files, a page at a time, with whose each one is (user_id, user_name). next is the offset of the following page, or null on the last one.

|  |  |
|---|---|
| Route | [`GET /api/admin/files`](api.md#get-apiadminfiles) |
| Read only | yes |
| Destructive | no |

**Arguments**

| Field | Type | Required | Limits | Description |
|---|---|---|---|---|
| `dir` | string | no | one of `asc`, `desc` | Default asc. |
| `limit` | integer | no | 1 to 1000; default `200` | Rows to return. Default 200. |
| `offset` | integer | no | at least 0 | Rows to skip: the next value of the previous page. |
| `q` | string | no |  | Keep files whose name or owner contains this, in any case. |
| `sort` | string | no | one of `name`, `user_name`, `size`, `created_at` | Field to sort the whole list by. Rows without it go last. |

## admin_list_invite_links

Group invite links, a page at a time: label, places used and left, expiry, and whether each still works. The links themselves are never shown again after creation. next is the offset of the following page, or null on the last one.

|  |  |
|---|---|
| Route | [`GET /api/admin/invite-links`](api.md#get-apiadmininvite-links) |
| Read only | yes |
| Destructive | no |

**Arguments**

| Field | Type | Required | Limits | Description |
|---|---|---|---|---|
| `dir` | string | no | one of `asc`, `desc` | Default asc. |
| `limit` | integer | no | 1 to 1000; default `200` | Rows to return. Default 200. |
| `offset` | integer | no | at least 0 | Rows to skip: the next value of the previous page. |
| `q` | string | no |  | Keep links whose label or maker contains this, in any case. |
| `sort` | string | no | one of `label`, `used`, `expires_at` | Field to sort the whole list by. Rows without it go last. |

## admin_list_mirrors

Every mirror, or with user_id only those that account is on, with each one's last sync, its report and any error.

|  |  |
|---|---|
| Route | [`GET /api/admin/mirrors`](api.md#get-apiadminmirrors) |
| Read only | yes |
| Destructive | no |

**Arguments**

| Field | Type | Required | Limits | Description |
|---|---|---|---|---|
| `user_id` | integer | no | at least 0 | Only the mirrors this account is on, either side. |

## admin_list_user_sessions

Where an account is signed in: every session, with when it started and was last seen. Addresses are shown to the owner and service accounts only. Nobody sees the owner's, and only the owner sees another admin's.

|  |  |
|---|---|
| Route | [`GET /api/admin/users/{user_id}/sessions`](api.md#get-apiadminusersuser_idsessions) |
| Read only | yes |
| Destructive | no |

**Arguments**

| Field | Type | Required | Limits | Description |
|---|---|---|---|---|
| `limit` | integer | no | 1 to 1000; default `200` | Rows to return. Default 200. |
| `offset` | integer | no | at least 0 | Rows to skip: the next value of the previous page. |
| `user_id` | integer | yes | at least 1 | The account's id, from GET /api/admin/users (admin_list_users over MCP). |

## admin_list_users

Accounts, a page at a time, including disabled ones, with each one's role and which is the owner. next is the offset of the following page, or null on the last one.

|  |  |
|---|---|
| Route | [`GET /api/admin/users`](api.md#get-apiadminusers) |
| Read only | yes |
| Destructive | no |

**Arguments**

| Field | Type | Required | Limits | Description |
|---|---|---|---|---|
| `dir` | string | no | one of `asc`, `desc` | Default asc. |
| `limit` | integer | no | 1 to 1000; default `200` | Rows to return. Default 200. |
| `offset` | integer | no | at least 0 | Rows to skip: the next value of the previous page. |
| `q` | string | no |  | Keep accounts whose name or username contains this, in any case. |
| `sort` | string | no | one of `display_name`, `role`, `disabled`, `created_at` | Field to sort the whole list by. Rows without it go last. |

## admin_list_view_links

The account's view links, newest first, with what each allows and whether it still opens the account. Revoked and expired ones stay listed for 30 days.

|  |  |
|---|---|
| Route | [`GET /api/admin/users/{user_id}/view-links`](api.md#get-apiadminusersuser_idview-links) |
| Read only | yes |
| Destructive | no |

**Arguments**

| Field | Type | Required | Limits | Description |
|---|---|---|---|---|
| `user_id` | integer | yes | at least 1 | The account's id, from GET /api/admin/users (admin_list_users over MCP). |

## admin_reissue_login

For someone who lost their device or their link: a fresh login link for their account. Answers with login_url (open it to sign in; it works once unless max_uses says otherwise), expires_at and max_uses. Any older link the account could still use stops working; its signed-in devices stay signed in. Revoking or deleting this API key voids the link while it is unused, and signs out every device it signed in.

|  |  |
|---|---|
| Route | [`POST /api/admin/users/{user_id}/reissue-login`](api.md#post-apiadminusersuser_idreissue-login) |
| Read only | no |
| Destructive | no |

**Arguments**

| Field | Type | Required | Limits | Description |
|---|---|---|---|---|
| `expires_in_minutes` | integer or null | no | 0 to 525600 | 0 never expires. Default auth.login_token_ttl_seconds for a link that works once, auth.multi_use_login_token_ttl_seconds otherwise. |
| `max_uses` | integer or null | no | 0 to 1000 | Sign-ins the link allows: 1-1000, or 0 for unlimited. Default 1. |
| `user_id` | integer | yes | at least 1 | The account's id, from GET /api/admin/users (admin_list_users over MCP). |

## admin_rename_invite_link

Change the label people see on an invite link's join page (1-80 characters). expect, when given, is the label you think it has now.

|  |  |
|---|---|
| Route | [`POST /api/admin/invite-links/{link_id}/rename`](api.md#post-apiadmininvite-linkslink_idrename) |
| Read only | no |
| Destructive | no |

**Arguments**

| Field | Type | Required | Limits | Description |
|---|---|---|---|---|
| `expect` | string or null | no |  | The label you think it has. Answers 409 if it has another. |
| `label` | string | yes | 1 to 80 characters | 1-80 characters. |
| `link_id` | string | yes |  | The link's id, from GET /api/admin/invite-links (admin_list_invite_links over MCP). |

## admin_rename_user

Change another account's display name (1-80 characters). Only the owner, or an instance admin, renames an admin. expect, when given, is the name you think it has now; if it changed meanwhile the rename is refused with the current name.

|  |  |
|---|---|
| Route | [`POST /api/admin/users/{user_id}/rename`](api.md#post-apiadminusersuser_idrename) |
| Read only | no |
| Destructive | no |

**Arguments**

| Field | Type | Required | Limits | Description |
|---|---|---|---|---|
| `display_name` | string | yes | 1 to 80 characters | 1-80 characters. |
| `expect` | string or null | no |  | The name you think they have. Answers 409 if it is another. |
| `user_id` | integer | yes | at least 1 | The account's id, from GET /api/admin/users (admin_list_users over MCP). |

## admin_reset_two_factor

For someone who lost both their phone and their recovery codes: switches their two-factor sign-in off so a login link lets them in again. Only the owner resets an admin's; the owner's is reset from a shell.

|  |  |
|---|---|
| Route | [`POST /api/admin/users/{user_id}/reset-two-factor`](api.md#post-apiadminusersuser_idreset-two-factor) |
| Read only | no |
| Destructive | yes |

**Arguments**

| Field | Type | Required | Limits | Description |
|---|---|---|---|---|
| `user_id` | integer | yes | at least 1 | The account's id, from GET /api/admin/users (admin_list_users over MCP). |

## admin_reset_two_factor_bulk

Runs admin_reset_two_factor once per item: items holds each call's arguments, shared the arguments they have in common (an item's own win). In order; one failing does not stop the rest, and the reply says how each went. At most 100 items.

|  |  |
|---|---|
| Route | [`POST /api/bulk/admin/users/reset-two-factor`](api.md#post-apibulkadminusersreset-two-factor) |
| Read only | no |
| Destructive | yes |

**Arguments**

| Field | Type | Required | Limits | Description |
|---|---|---|---|---|
| `items` | array of object | yes |  | One entry per thing to change: its id, and any field that differs from shared. |
| `items[].user_id` | integer | yes | at least 1 | The account's id, from GET /api/admin/users (admin_list_users over MCP). |
| `shared` | object | no |  | Fields every item gets, unless the item sets its own. |

## admin_restore_invite_link

Bring back an invite link deleted in the last few minutes, working as before. The link then counts as this key's: revoking the key switches it off.

|  |  |
|---|---|
| Route | [`POST /api/admin/invite-links/{link_id}/restore`](api.md#post-apiadmininvite-linkslink_idrestore) |
| Read only | no |
| Destructive | no |

**Arguments**

| Field | Type | Required | Limits | Description |
|---|---|---|---|---|
| `link_id` | string | yes |  | The link's id, from GET /api/admin/invite-links (admin_list_invite_links over MCP). |

## admin_restore_invite_link_bulk

Runs admin_restore_invite_link once per item: items holds each call's arguments, shared the arguments they have in common (an item's own win). In order; one failing does not stop the rest, and the reply says how each went. At most 100 items.

|  |  |
|---|---|
| Route | [`POST /api/bulk/admin/invite-links/restore`](api.md#post-apibulkadmininvite-linksrestore) |
| Read only | no |
| Destructive | no |

**Arguments**

| Field | Type | Required | Limits | Description |
|---|---|---|---|---|
| `items` | array of object | yes |  | One entry per thing to change: its id, and any field that differs from shared. |
| `items[].link_id` | string | yes |  | The link's id, from GET /api/admin/invite-links (admin_list_invite_links over MCP). |
| `shared` | object | no |  | Fields every item gets, unless the item sets its own. |

## admin_revoke_access

For an account that may be compromised: ends every session and voids its live login link and every API key it holds, at once. The account stays enabled; admin_reissue_login lets its owner back in. The owner and your own account cannot be revoked.

|  |  |
|---|---|
| Route | [`POST /api/admin/users/{user_id}/revoke-access`](api.md#post-apiadminusersuser_idrevoke-access) |
| Read only | no |
| Destructive | yes |

**Arguments**

| Field | Type | Required | Limits | Description |
|---|---|---|---|---|
| `user_id` | integer | yes | at least 1 | The account's id, from GET /api/admin/users (admin_list_users over MCP). |

## admin_revoke_access_bulk

Runs admin_revoke_access once per item: items holds each call's arguments, shared the arguments they have in common (an item's own win). In order; one failing does not stop the rest, and the reply says how each went. At most 100 items.

|  |  |
|---|---|
| Route | [`POST /api/bulk/admin/users/revoke-access`](api.md#post-apibulkadminusersrevoke-access) |
| Read only | no |
| Destructive | yes |

**Arguments**

| Field | Type | Required | Limits | Description |
|---|---|---|---|---|
| `items` | array of object | yes |  | One entry per thing to change: its id, and any field that differs from shared. |
| `items[].user_id` | integer | yes | at least 1 | The account's id, from GET /api/admin/users (admin_list_users over MCP). |
| `shared` | object | no |  | Fields every item gets, unless the item sets its own. |

## admin_revoke_invite_link

Stop an invite link from letting anyone else join or sign in through it. Accounts it already made keep working. Cannot be switched back on.

|  |  |
|---|---|
| Route | [`POST /api/admin/invite-links/{link_id}/revoke`](api.md#post-apiadmininvite-linkslink_idrevoke) |
| Read only | no |
| Destructive | yes |

**Arguments**

| Field | Type | Required | Limits | Description |
|---|---|---|---|---|
| `link_id` | string | yes |  | The link's id, from GET /api/admin/invite-links (admin_list_invite_links over MCP). |

## admin_revoke_invite_link_bulk

Runs admin_revoke_invite_link once per item: items holds each call's arguments, shared the arguments they have in common (an item's own win). In order; one failing does not stop the rest, and the reply says how each went. At most 100 items.

|  |  |
|---|---|
| Route | [`POST /api/bulk/admin/invite-links/revoke`](api.md#post-apibulkadmininvite-linksrevoke) |
| Read only | no |
| Destructive | yes |

**Arguments**

| Field | Type | Required | Limits | Description |
|---|---|---|---|---|
| `items` | array of object | yes |  | One entry per thing to change: its id, and any field that differs from shared. |
| `items[].link_id` | string | yes |  | The link's id, from GET /api/admin/invite-links (admin_list_invite_links over MCP). |
| `shared` | object | no |  | Fields every item gets, unless the item sets its own. |

## admin_revoke_user_session

End one of an account's sessions, rather than all of them with admin_revoke_access.

|  |  |
|---|---|
| Route | [`POST /api/admin/users/{user_id}/sessions/{session_id}/revoke`](api.md#post-apiadminusersuser_idsessionssession_idrevoke) |
| Read only | no |
| Destructive | yes |

**Arguments**

| Field | Type | Required | Limits | Description |
|---|---|---|---|---|
| `session_id` | string | yes |  | The device's id, from GET /api/account/sessions or GET /api/admin/users/{user_id}/sessions (list_my_sessions or admin_list_user_sessions over MCP). |
| `user_id` | integer | yes | at least 1 | The account's id, from GET /api/admin/users (admin_list_users over MCP). |

## admin_revoke_user_session_bulk

Runs admin_revoke_user_session once per item: items holds each call's arguments, shared the arguments they have in common (an item's own win). In order; one failing does not stop the rest, and the reply says how each went. At most 100 items.

|  |  |
|---|---|
| Route | [`POST /api/bulk/admin/users/sessions/revoke`](api.md#post-apibulkadminuserssessionsrevoke) |
| Read only | no |
| Destructive | yes |

**Arguments**

| Field | Type | Required | Limits | Description |
|---|---|---|---|---|
| `items` | array of object | yes |  | One entry per thing to change: its id, and any field that differs from shared. |
| `items[].session_id` | string | yes |  | The device's id, from GET /api/account/sessions or GET /api/admin/users/{user_id}/sessions (list_my_sessions or admin_list_user_sessions over MCP). |
| `items[].user_id` | integer | yes | at least 1 | The account's id, from GET /api/admin/users (admin_list_users over MCP). |
| `shared` | object | no |  | Fields every item gets, unless the item sets its own. |

## admin_revoke_view_link

The link stops working, and every view it has open ends. The owner rule applies.

|  |  |
|---|---|
| Route | [`POST /api/admin/users/{user_id}/view-links/{link_id}/revoke`](api.md#post-apiadminusersuser_idview-linkslink_idrevoke) |
| Read only | no |
| Destructive | yes |

**Arguments**

| Field | Type | Required | Limits | Description |
|---|---|---|---|---|
| `link_id` | string | yes | 1 to 64 characters | The link's id, from the list of the account's view links. |
| `user_id` | integer | yes | at least 1 | The account's id, from GET /api/admin/users (admin_list_users over MCP). |

## admin_set_invite_link_limits

Set how many people the link may take in (never fewer than have joined) and, when days is given, a new expiry counted from now. The link then counts as this key's: revoking the key switches it off.

|  |  |
|---|---|
| Route | [`POST /api/admin/invite-links/{link_id}/limits`](api.md#post-apiadmininvite-linkslink_idlimits) |
| Read only | no |
| Destructive | no |

**Arguments**

| Field | Type | Required | Limits | Description |
|---|---|---|---|---|
| `days` | integer or null | no | 1 to 365 | Counted from now. Leave out to keep the expiry. |
| `link_id` | string | yes |  | The link's id, from GET /api/admin/invite-links (admin_list_invite_links over MCP). |
| `max_uses` | integer | yes | 1 to 1000 | Not fewer than have joined. |

## admin_set_theme_defaults

Replace the theme list everyone without their own list sees, 1 to 40 themes in the Theme schema of the API reference. null puts the built-in themes back.

|  |  |
|---|---|
| Route | [`POST /api/admin/theme-defaults`](api.md#post-apiadmintheme-defaults) |
| Read only | no |
| Destructive | no |

**Arguments**

| Field | Type | Required | Limits | Description |
|---|---|---|---|---|
| `builtins` | integer | no |  | Which built-in themes this list has seen: the highest since in Theme.builtIn (static/js/theme.js) when it was saved. Built-in themes added after that join the list the browser shows. Left out: 0, the first ones. |
| `themes` | array of object or null | no |  | 1 to 40 themes. null goes back to the built-in ones. |
| `themes[].accent` | string | yes |  | The main color: what you can press. |
| `themes[].background` | string | no |  | The page. Left out: the mode's own. |
| `themes[].button` | object or null | no |  | How the theme's buttons look. A choice left out is the default (rounded, normal, raised, normal). |
| `themes[].button.case` | string | no | one of `normal`, `upper` |  |
| `themes[].button.depth` | string | no | one of `flat`, `raised`, `glossy` |  |
| `themes[].button.shape` | string | no | one of `square`, `soft`, `rounded`, `pill` |  |
| `themes[].button.weight` | string | no | one of `normal`, `medium`, `bold` |  |
| `themes[].dark` | object or null | no |  | A light theme's colors for dark mode, kept while it is light. Switching the theme to dark swaps them in. A light theme's light (or a dark theme's dark) is dropped. |
| `themes[].dark.accent` | string | yes |  | The main color: what you can press. |
| `themes[].dark.background` | string | no |  | The page. Left out: the mode's own. |
| `themes[].dark.overrides` | map of string | no |  | Worked-out colors replaced by name: text, accent, accentFg, accentText, second, secondFg, secondText, link, navLink, background, surface, nested, chrome, bar (the bar across the top), barText, info, infoBorder, border, rowOdd and rowEven (alternating table rows), and for each button variant V (Secondary, Success, Danger, Warning, Info, Light, Dark) btnV, btnVFg and btnVText. Leaving one out puts the readable color back. |
| `themes[].dark.second` | string | yes |  | Says where you are: active nav item, headings, info. |
| `themes[].dark.surface` | string | no |  | Cards. Left out: the mode's own. |
| `themes[].id` | string | yes |  | Lower-case letters, digits, - and _, up to 32. |
| `themes[].light` | object or null | no |  | A dark theme's colors for light mode, kept while it is dark. Switching the theme to light swaps them in. |
| `themes[].light.accent` | string | yes |  | The main color: what you can press. |
| `themes[].light.background` | string | no |  | The page. Left out: the mode's own. |
| `themes[].light.overrides` | map of string | no |  | Worked-out colors replaced by name: text, accent, accentFg, accentText, second, secondFg, secondText, link, navLink, background, surface, nested, chrome, bar (the bar across the top), barText, info, infoBorder, border, rowOdd and rowEven (alternating table rows), and for each button variant V (Secondary, Success, Danger, Warning, Info, Light, Dark) btnV, btnVFg and btnVText. Leaving one out puts the readable color back. |
| `themes[].light.second` | string | yes |  | Says where you are: active nav item, headings, info. |
| `themes[].light.surface` | string | no |  | Cards. Left out: the mode's own. |
| `themes[].mode` | string | yes | one of `light`, `dark` |  |
| `themes[].name` | string | yes |  | 1 to 60 characters. |
| `themes[].overrides` | map of string | no |  | Worked-out colors replaced by name: text, accent, accentFg, accentText, second, secondFg, secondText, link, navLink, background, surface, nested, chrome, bar (the bar across the top), barText, info, infoBorder, border, rowOdd and rowEven (alternating table rows), and for each button variant V (Secondary, Success, Danger, Warning, Info, Light, Dark) btnV, btnVFg and btnVText. Leaving one out puts the readable color back. |
| `themes[].second` | string | yes |  | Says where you are: active nav item, headings, info. |
| `themes[].surface` | string | no |  | Cards. Left out: the mode's own. |

## admin_set_user_disabled

Switch an account off (disabled: true) or back on (false). Disabling signs it out everywhere and voids its live login link; its API keys stop working while it is off. Reversible. The owner and your own account cannot be disabled.

|  |  |
|---|---|
| Route | [`POST /api/admin/users/{user_id}/disabled`](api.md#post-apiadminusersuser_iddisabled) |
| Read only | no |
| Destructive | no |

**Arguments**

| Field | Type | Required | Limits | Description |
|---|---|---|---|---|
| `disabled` | boolean | yes |  |  |
| `user_id` | integer | yes | at least 1 | The account's id, from GET /api/admin/users (admin_list_users over MCP). |

## admin_set_user_disabled_bulk

Runs admin_set_user_disabled once per item: items holds each call's arguments, shared the arguments they have in common (an item's own win). In order; one failing does not stop the rest, and the reply says how each went. At most 100 items.

|  |  |
|---|---|
| Route | [`POST /api/bulk/admin/users/disabled`](api.md#post-apibulkadminusersdisabled) |
| Read only | no |
| Destructive | no |

**Arguments**

| Field | Type | Required | Limits | Description |
|---|---|---|---|---|
| `items` | array of object | yes |  | One entry per thing to change: its id, and any field that differs from shared. |
| `items[].disabled` | boolean | no |  |  |
| `items[].user_id` | integer | yes | at least 1 | The account's id, from GET /api/admin/users (admin_list_users over MCP). |
| `shared` | object | no |  | Fields every item gets, unless the item sets its own. |
| `shared.disabled` | boolean | no |  |  |

## admin_set_user_expiry

expires_at is when the account stops working (RFC 3339), or null for never. Once it passes the account counts as disabled: sign-in, its sessions and its keys stop, and housekeeping disables it and revokes its access. A later expiry does not re-enable an account housekeeping already disabled. It must be in the future. The owner's account never expires, nobody sets their own, and only the owner sets an admin's.

|  |  |
|---|---|
| Route | [`POST /api/admin/users/{user_id}/expiry`](api.md#post-apiadminusersuser_idexpiry) |
| Read only | no |
| Destructive | no |

**Arguments**

| Field | Type | Required | Limits | Description |
|---|---|---|---|---|
| `expires_at` | string (date-time) or null | yes |  | When the account stops working (RFC 3339), or null for never. |
| `user_id` | integer | yes | at least 1 | The account's id, from GET /api/admin/users (admin_list_users over MCP). |

## admin_set_user_role

Make an account an admin, an ordinary user, or a viewer, who may read but change nothing. Only the owner takes an admin's rights away; the owner is always an admin, and nobody changes their own role. Becoming an admin ends the account's sessions and live login link. Inside an instance, only the owner makes or unmakes an instance_admin, and an instance_admin may take an admin's rights away.

|  |  |
|---|---|
| Route | [`POST /api/admin/users/{user_id}/role`](api.md#post-apiadminusersuser_idrole) |
| Read only | no |
| Destructive | no |

**Arguments**

| Field | Type | Required | Limits | Description |
|---|---|---|---|---|
| `role` | string | yes | one of `instance_admin`, `admin`, `user`, `viewer` |  |
| `user_id` | integer | yes | at least 1 | The account's id, from GET /api/admin/users (admin_list_users over MCP). |

## admin_set_user_role_bulk

Runs admin_set_user_role once per item: items holds each call's arguments, shared the arguments they have in common (an item's own win). In order; one failing does not stop the rest, and the reply says how each went. At most 100 items.

|  |  |
|---|---|
| Route | [`POST /api/bulk/admin/users/role`](api.md#post-apibulkadminusersrole) |
| Read only | no |
| Destructive | no |

**Arguments**

| Field | Type | Required | Limits | Description |
|---|---|---|---|---|
| `items` | array of object | yes |  | One entry per thing to change: its id, and any field that differs from shared. |
| `items[].role` | string | no | one of `instance_admin`, `admin`, `user`, `viewer` |  |
| `items[].user_id` | integer | yes | at least 1 | The account's id, from GET /api/admin/users (admin_list_users over MCP). |
| `shared` | object | no |  | Fields every item gets, unless the item sets its own. |
| `shared.role` | string | no | one of `instance_admin`, `admin`, `user`, `viewer` |  |

## admin_set_user_theme

Put one theme (the Theme schema) on another account and make it the one it uses. It starts from the list the account sees now (its own, else the defaults, else the built-in ones), replaces the theme with the same id or adds it at the end (at most 40), and saves that as the account's own list. Only the owner does this to an admin, and nobody to the owner.

|  |  |
|---|---|
| Route | [`POST /api/admin/users/{user_id}/theme`](api.md#post-apiadminusersuser_idtheme) |
| Read only | no |
| Destructive | no |

**Arguments**

| Field | Type | Required | Limits | Description |
|---|---|---|---|---|
| `theme` | object | yes |  | The theme to put on the account and make its pick, in the Theme schema. One with the same id replaces it. |
| `theme.accent` | string | yes |  | The main color: what you can press. |
| `theme.background` | string | no |  | The page. Left out: the mode's own. |
| `theme.button` | object or null | no |  | How the theme's buttons look. A choice left out is the default (rounded, normal, raised, normal). |
| `theme.button.case` | string | no | one of `normal`, `upper` |  |
| `theme.button.depth` | string | no | one of `flat`, `raised`, `glossy` |  |
| `theme.button.shape` | string | no | one of `square`, `soft`, `rounded`, `pill` |  |
| `theme.button.weight` | string | no | one of `normal`, `medium`, `bold` |  |
| `theme.dark` | object or null | no |  | A light theme's colors for dark mode, kept while it is light. Switching the theme to dark swaps them in. A light theme's light (or a dark theme's dark) is dropped. |
| `theme.dark.accent` | string | yes |  | The main color: what you can press. |
| `theme.dark.background` | string | no |  | The page. Left out: the mode's own. |
| `theme.dark.overrides` | map of string | no |  | Worked-out colors replaced by name: text, accent, accentFg, accentText, second, secondFg, secondText, link, navLink, background, surface, nested, chrome, bar (the bar across the top), barText, info, infoBorder, border, rowOdd and rowEven (alternating table rows), and for each button variant V (Secondary, Success, Danger, Warning, Info, Light, Dark) btnV, btnVFg and btnVText. Leaving one out puts the readable color back. |
| `theme.dark.second` | string | yes |  | Says where you are: active nav item, headings, info. |
| `theme.dark.surface` | string | no |  | Cards. Left out: the mode's own. |
| `theme.id` | string | yes |  | Lower-case letters, digits, - and _, up to 32. |
| `theme.light` | object or null | no |  | A dark theme's colors for light mode, kept while it is dark. Switching the theme to light swaps them in. |
| `theme.light.accent` | string | yes |  | The main color: what you can press. |
| `theme.light.background` | string | no |  | The page. Left out: the mode's own. |
| `theme.light.overrides` | map of string | no |  | Worked-out colors replaced by name: text, accent, accentFg, accentText, second, secondFg, secondText, link, navLink, background, surface, nested, chrome, bar (the bar across the top), barText, info, infoBorder, border, rowOdd and rowEven (alternating table rows), and for each button variant V (Secondary, Success, Danger, Warning, Info, Light, Dark) btnV, btnVFg and btnVText. Leaving one out puts the readable color back. |
| `theme.light.second` | string | yes |  | Says where you are: active nav item, headings, info. |
| `theme.light.surface` | string | no |  | Cards. Left out: the mode's own. |
| `theme.mode` | string | yes | one of `light`, `dark` |  |
| `theme.name` | string | yes |  | 1 to 60 characters. |
| `theme.overrides` | map of string | no |  | Worked-out colors replaced by name: text, accent, accentFg, accentText, second, secondFg, secondText, link, navLink, background, surface, nested, chrome, bar (the bar across the top), barText, info, infoBorder, border, rowOdd and rowEven (alternating table rows), and for each button variant V (Secondary, Success, Danger, Warning, Info, Light, Dark) btnV, btnVFg and btnVText. Leaving one out puts the readable color back. |
| `theme.second` | string | yes |  | Says where you are: active nav item, headings, info. |
| `theme.surface` | string | no |  | Cards. Left out: the mode's own. |
| `user_id` | integer | yes | at least 1 | The account's id, from GET /api/admin/users (admin_list_users over MCP). |

## admin_storage

How many bytes everyone's files use together, and this instance's storage limit (0 for none).

|  |  |
|---|---|
| Route | [`GET /api/admin/storage`](api.md#get-apiadminstorage) |
| Read only | yes |
| Destructive | no |

**Arguments**

| Field | Type | Required | Limits | Description |
|---|---|---|---|---|

## admin_switch_on_invite_link

Undo admin_revoke_invite_link: anyone still holding the link can use it again. The link then counts as this key's: revoking the key switches it off.

|  |  |
|---|---|
| Route | [`POST /api/admin/invite-links/{link_id}/switch-on`](api.md#post-apiadmininvite-linkslink_idswitch-on) |
| Read only | no |
| Destructive | no |

**Arguments**

| Field | Type | Required | Limits | Description |
|---|---|---|---|---|
| `link_id` | string | yes |  | The link's id, from GET /api/admin/invite-links (admin_list_invite_links over MCP). |

## admin_switch_on_invite_link_bulk

Runs admin_switch_on_invite_link once per item: items holds each call's arguments, shared the arguments they have in common (an item's own win). In order; one failing does not stop the rest, and the reply says how each went. At most 100 items.

|  |  |
|---|---|
| Route | [`POST /api/bulk/admin/invite-links/switch-on`](api.md#post-apibulkadmininvite-linksswitch-on) |
| Read only | no |
| Destructive | no |

**Arguments**

| Field | Type | Required | Limits | Description |
|---|---|---|---|---|
| `items` | array of object | yes |  | One entry per thing to change: its id, and any field that differs from shared. |
| `items[].link_id` | string | yes |  | The link's id, from GET /api/admin/invite-links (admin_list_invite_links over MCP). |
| `shared` | object | no |  | Fields every item gets, unless the item sets its own. |

## admin_sync_mirror

Runs the mirror's sync now and answers with it; the sync also runs on its own every 30 seconds or so.

|  |  |
|---|---|
| Route | [`POST /api/admin/mirrors/{mirror_id}/sync`](api.md#post-apiadminmirrorsmirror_idsync) |
| Read only | no |
| Destructive | no |

**Arguments**

| Field | Type | Required | Limits | Description |
|---|---|---|---|---|
| `mirror_id` | integer | yes | at least 1 | The mirror's id, from GET /api/admin/mirrors (admin_list_mirrors over MCP). |

## automation_create

Steps that name no device are done on the one that set it off. What an automation does never sets off another.

|  |  |
|---|---|
| Route | [`POST /api/automations`](api.md#post-apiautomations) |
| Read only | no |
| Destructive | no |

**Arguments**

| Field | Type | Required | Limits | Description |
|---|---|---|---|---|
| `after` | string | no |  | Only from this time of day, like 22:00. Give before as well; it may be earlier, for over midnight. |
| `app` | string | no |  | Only while this app is the one playing. Empty: any. |
| `before` | string | no |  | Only until this time of day. |
| `cooldown_seconds` | integer | no | default `10` | Not again within this many seconds. Default 10. |
| `days` | array of integer | no |  | Only on these days: 0 is Monday, 6 is Sunday. Empty: any. |
| `device_id` | string | no |  | Only on this device. Empty: on any. |
| `enabled` | boolean | no | default `true` |  |
| `name` | string | yes |  | 1 to 60 characters. |
| `steps` | array of object | yes |  | 1 to 30, done in order. One that fails ends it. |
| `steps[].action` | string | no | one of `tap`, `double`, `hold` | press: default tap. |
| `steps[].app` | string | no |  | app: an app's id, or a link one opens. |
| `steps[].button` | string | no | one of `up`, `down`, `left`, `right`, `select`, `menu`, `home`, `top_menu`, `play`, `pause`, `play_pause`, `stop`, `next`, `previous`, `skip_forward`, `skip_backward`, `volume_up`, `volume_down`, `mute`, `channel_up`, `channel_down`, `screensaver`, `guide`, `control_center` | press: which one. |
| `steps[].device_id` | string | no |  | The device to do it on. Left out: the one the scene is run on, or the one that set the automation off. |
| `steps[].fade` | number | no |  | volume: seconds to get there, up to 60. Left out: at once. |
| `steps[].level` | number | no |  | volume: 0 to 100. |
| `steps[].message` | string | no |  | webhook: sent with the automation.fired event. Not inside a scene. |
| `steps[].mode` | string | no | one of `light`, `dark` | appearance: how the Apple TV's screens look. |
| `steps[].on` | boolean | no |  | power: on or off. |
| `steps[].scene_id` | string | no |  | scene: whose steps to do. Not inside a scene. |
| `steps[].seconds` | number | no |  | wait: up to 120 in all. |
| `steps[].speakers` | array of string | no |  | speakers: what the Apple TV plays through, by the ids from GET /api/devices/{device_id}/speakers. |
| `steps[].text` | string | no |  | siri: what to ask the Apple TV's Siri, such as: Play Yesterday by The Beatles. |
| `steps[].type` | string | yes | one of `press`, `app`, `volume`, `speakers`, `power`, `appearance`, `siri`, `wait`, `scene`, `webhook` |  |
| `trigger` | string | yes | one of `headphones_connected`, `headphones_disconnected`, `playing_started`, `playing_paused`, `playing_stopped`, `app_opened`, `app_in_front`, `power_on`, `power_off` |  |
| `zone` | string | yes |  | An IANA time zone, like America/New_York. |

## automation_delete

It can be put back for a few minutes.

|  |  |
|---|---|
| Route | [`POST /api/automations/{automation_id}/delete`](api.md#post-apiautomationsautomation_iddelete) |
| Read only | no |
| Destructive | yes |

**Arguments**

| Field | Type | Required | Limits | Description |
|---|---|---|---|---|
| `automation_id` | string | yes |  | The automation's id, from GET /api/automations (automations_list over MCP). |

## automation_restore

One deleted in the last few minutes, with its steps and conditions.

|  |  |
|---|---|
| Route | [`POST /api/automations/{automation_id}/restore`](api.md#post-apiautomationsautomation_idrestore) |
| Read only | no |
| Destructive | no |

**Arguments**

| Field | Type | Required | Limits | Description |
|---|---|---|---|---|
| `automation_id` | string | yes |  | The automation's id, from GET /api/automations (automations_list over MCP). |

## automation_run

Does its steps whether or not it is switched on, and whatever its conditions say.

|  |  |
|---|---|
| Route | [`POST /api/automations/{automation_id}/run`](api.md#post-apiautomationsautomation_idrun) |
| Read only | no |
| Destructive | no |

**Arguments**

| Field | Type | Required | Limits | Description |
|---|---|---|---|---|
| `automation_id` | string | yes |  | The automation's id, from GET /api/automations (automations_list over MCP). |
| `device_id` | string | no |  | The device to act as if it had set it off. Needed when the automation is for any device. |

## automation_update

Everything about it is replaced by what you send.

|  |  |
|---|---|
| Route | [`POST /api/automations/{automation_id}`](api.md#post-apiautomationsautomation_id) |
| Read only | no |
| Destructive | no |

**Arguments**

| Field | Type | Required | Limits | Description |
|---|---|---|---|---|
| `after` | string | no |  | Only from this time of day, like 22:00. Give before as well; it may be earlier, for over midnight. |
| `app` | string | no |  | Only while this app is the one playing. Empty: any. |
| `automation_id` | string | yes |  | The automation's id, from GET /api/automations (automations_list over MCP). |
| `before` | string | no |  | Only until this time of day. |
| `cooldown_seconds` | integer | no | default `10` | Not again within this many seconds. Default 10. |
| `days` | array of integer | no |  | Only on these days: 0 is Monday, 6 is Sunday. Empty: any. |
| `device_id` | string | no |  | Only on this device. Empty: on any. |
| `enabled` | boolean | no | default `true` |  |
| `name` | string | yes |  | 1 to 60 characters. |
| `steps` | array of object | yes |  | 1 to 30, done in order. One that fails ends it. |
| `steps[].action` | string | no | one of `tap`, `double`, `hold` | press: default tap. |
| `steps[].app` | string | no |  | app: an app's id, or a link one opens. |
| `steps[].button` | string | no | one of `up`, `down`, `left`, `right`, `select`, `menu`, `home`, `top_menu`, `play`, `pause`, `play_pause`, `stop`, `next`, `previous`, `skip_forward`, `skip_backward`, `volume_up`, `volume_down`, `mute`, `channel_up`, `channel_down`, `screensaver`, `guide`, `control_center` | press: which one. |
| `steps[].device_id` | string | no |  | The device to do it on. Left out: the one the scene is run on, or the one that set the automation off. |
| `steps[].fade` | number | no |  | volume: seconds to get there, up to 60. Left out: at once. |
| `steps[].level` | number | no |  | volume: 0 to 100. |
| `steps[].message` | string | no |  | webhook: sent with the automation.fired event. Not inside a scene. |
| `steps[].mode` | string | no | one of `light`, `dark` | appearance: how the Apple TV's screens look. |
| `steps[].on` | boolean | no |  | power: on or off. |
| `steps[].scene_id` | string | no |  | scene: whose steps to do. Not inside a scene. |
| `steps[].seconds` | number | no |  | wait: up to 120 in all. |
| `steps[].speakers` | array of string | no |  | speakers: what the Apple TV plays through, by the ids from GET /api/devices/{device_id}/speakers. |
| `steps[].text` | string | no |  | siri: what to ask the Apple TV's Siri, such as: Play Yesterday by The Beatles. |
| `steps[].type` | string | yes | one of `press`, `app`, `volume`, `speakers`, `power`, `appearance`, `siri`, `wait`, `scene`, `webhook` |  |
| `trigger` | string | yes | one of `headphones_connected`, `headphones_disconnected`, `playing_started`, `playing_paused`, `playing_stopped`, `app_opened`, `app_in_front`, `power_on`, `power_off` |  |
| `version` | integer or null | no |  | The version you were looking at: a 409 when somebody changed it since. Left out, the edit goes through. |
| `zone` | string | yes |  | An IANA time zone, like America/New_York. |

## automations_list

With when each last ran and how it went.

|  |  |
|---|---|
| Route | [`GET /api/automations`](api.md#get-apiautomations) |
| Read only | yes |
| Destructive | no |

**Arguments**

| Field | Type | Required | Limits | Description |
|---|---|---|---|---|

## cancel_my_login_link

Void your account's live login link without making a new one. Devices it already signed in stay signed in. Answers with removed: 0 or 1.

|  |  |
|---|---|
| Route | [`POST /api/account/login-link/cancel`](api.md#post-apiaccountlogin-linkcancel) |
| Read only | no |
| Destructive | yes |

**Arguments**

| Field | Type | Required | Limits | Description |
|---|---|---|---|---|

## create_my_login_link

A link that signs your own account in on a browser or another device. An API key may ask only if your account let it, from a browser session (POST /api/keys/{key_id}/sign-in); its link works once, for at most 15 minutes. Only works if this key was allowed to make sign-in links, on the API keys card. Answers with login_url (open it to sign in; it works once, for at most 15 minutes), expires_at and max_uses. Any older link the account could still use stops working; its signed-in devices stay signed in. Revoking or deleting this API key voids the link while it is unused, and signs out every device it signed in.

|  |  |
|---|---|
| Route | [`POST /api/account/login-link`](api.md#post-apiaccountlogin-link) |
| Read only | no |
| Destructive | no |

**Arguments**

| Field | Type | Required | Limits | Description |
|---|---|---|---|---|
| `expires_in_minutes` | integer or null | no | 0 to 525600 | 0 never expires. Default auth.login_token_ttl_seconds for a link that works once, auth.multi_use_login_token_ttl_seconds otherwise. |
| `max_uses` | integer or null | no | 0 to 1000 | Sign-ins the link allows: 1-1000, or 0 for unlimited. Default 1. |

## device_add

By found_id or by address. An Apple TV then has to be paired; a HomePod works at once if its Home lets people on the same network use it.

|  |  |
|---|---|
| Route | [`POST /api/devices`](api.md#post-apidevices) |
| Read only | no |
| Destructive | no |

**Arguments**

| Field | Type | Required | Limits | Description |
|---|---|---|---|---|
| `address` | string | no |  | Or its IPv4 address, for one that is not found by itself. An Apple TV with the Tailscale app can be added by its Tailscale address (100.x.y.z) from anywhere. |
| `found_id` | string | no |  | A found device's id, from GET /api/devices/found. |
| `name` | string | no |  | Left out: what the device calls itself. |

## device_apps

Needs the companion pairing. The list is kept, so it is there while the device sleeps.

|  |  |
|---|---|
| Route | [`GET /api/devices/{device_id}/apps`](api.md#get-apidevicesdevice_idapps) |
| Read only | yes |
| Destructive | no |

**Arguments**

| Field | Type | Required | Limits | Description |
|---|---|---|---|---|
| `device_id` | string | yes |  | The device's id, from GET /api/devices (devices_list over MCP). |
| `refresh` | boolean | no |  | Ask the device again rather than answer with the list it gave last. |

## device_ask_siri

Answers once it is said or typed. What Siri makes of it is on the TV's screen and does not come back. The recording is not kept. Answers 409, with the reason, when the device is asleep, out of reach or cannot do it right now.

|  |  |
|---|---|
| Route | [`POST /api/devices/{device_id}/siri`](api.md#post-apidevicesdevice_idsiri) |
| Read only | no |
| Destructive | no |

**Arguments**

| Field | Type | Required | Limits | Description |
|---|---|---|---|---|
| `device_id` | string | yes |  | The device's id, from GET /api/devices (devices_list over MCP). |
| `sound` | string | no | at most 640000 characters | In place of text, a recording: 16-bit little-endian mono samples at 16000 a second, in base64, 15 seconds at most. Not taken while Type to Siri is on. |
| `text` | string | no | at most 200 characters | What to ask, such as: Play Yesterday by The Beatles. It is typed when Type to Siri is on in the TV's settings. Otherwise the server speaks it, in English. |

## device_audio_languages

Where can has audio_language. Answers 409, with the reason, when the device is asleep, out of reach or cannot do it right now.

|  |  |
|---|---|
| Route | [`GET /api/devices/{device_id}/audio-languages`](api.md#get-apidevicesdevice_idaudio-languages) |
| Read only | yes |
| Destructive | no |

**Arguments**

| Field | Type | Required | Limits | Description |
|---|---|---|---|---|
| `device_id` | string | yes |  | The device's id, from GET /api/devices (devices_list over MCP). |

## device_captions

The Apple TV's own setting, for every app that follows it. Where can has captions. Answers 409, with the reason, when the device is asleep, out of reach or cannot do it right now.

|  |  |
|---|---|
| Route | [`GET /api/devices/{device_id}/captions`](api.md#get-apidevicesdevice_idcaptions) |
| Read only | yes |
| Destructive | no |

**Arguments**

| Field | Type | Required | Limits | Description |
|---|---|---|---|---|
| `device_id` | string | yes |  | The device's id, from GET /api/devices (devices_list over MCP). |

## device_close_apps

In the app switcher, as a person does it, so what plays stops and the remote is busy meanwhile. Answers when none is left, about 9 seconds for every 3 apps. Answers 409, with the reason, when the device is asleep, out of reach or cannot do it right now.

|  |  |
|---|---|
| Route | [`POST /api/devices/{device_id}/close-apps`](api.md#post-apidevicesdevice_idclose-apps) |
| Read only | no |
| Destructive | no |

**Arguments**

| Field | Type | Required | Limits | Description |
|---|---|---|---|---|
| `device_id` | string | yes |  | The device's id, from GET /api/devices (devices_list over MCP). |

## device_forget

Its pairing goes with it. It can be put back for a few minutes.

|  |  |
|---|---|
| Route | [`POST /api/devices/{device_id}/delete`](api.md#post-apidevicesdevice_iddelete) |
| Read only | no |
| Destructive | yes |

**Arguments**

| Field | Type | Required | Limits | Description |
|---|---|---|---|---|
| `device_id` | string | yes |  | The device's id, from GET /api/devices (devices_list over MCP). |

## device_get

The same as its entry in GET /api/devices.

|  |  |
|---|---|
| Route | [`GET /api/devices/{device_id}`](api.md#get-apidevicesdevice_id) |
| Read only | yes |
| Destructive | no |

**Arguments**

| Field | Type | Required | Limits | Description |
|---|---|---|---|---|
| `device_id` | string | yes |  | The device's id, from GET /api/devices (devices_list over MCP). |

## device_get_text

Needs the companion pairing, and a text field open on the screen.

|  |  |
|---|---|
| Route | [`GET /api/devices/{device_id}/text`](api.md#get-apidevicesdevice_idtext) |
| Read only | yes |
| Destructive | no |

**Arguments**

| Field | Type | Required | Limits | Description |
|---|---|---|---|---|
| `device_id` | string | yes |  | The device's id, from GET /api/devices (devices_list over MCP). |

## device_launch

Needs the companion pairing. A Twitch channel (https://www.twitch.tv/name) is looked up in Twitch's own search with the remote's buttons and its first result opened, as its app takes no links: the answer comes after about 40 seconds, and nothing else should press buttons on that TV meanwhile. A Spotify link (album, artist, track, playlist, show or episode) is looked up by name in Spotify's search the same way, and its first result played. A TCM film (https://www.tcm.com/watchtcm/titles/ID, from GET /api/tcm/films) is walked to in TCM's list and played, which takes up to a minute and a half. Answers 409, with the reason, when the device is asleep, out of reach or cannot do it right now.

|  |  |
|---|---|
| Route | [`POST /api/devices/{device_id}/launch`](api.md#post-apidevicesdevice_idlaunch) |
| Read only | no |
| Destructive | no |

**Arguments**

| Field | Type | Required | Limits | Description |
|---|---|---|---|---|
| `app` | string | yes |  | An app's id, from GET /api/devices/{device_id}/apps, or a link an app opens (https://www.youtube.com/watch?v=..., https://music.apple.com/..., or an app's own scheme). |
| `device_id` | string | yes |  | The device's id, from GET /api/devices (devices_list over MCP). |
| `shuffle` | boolean | no |  | Shuffle the playlist or album once it plays. Does nothing when the app cannot shuffle. |
| `speakers` | array of string | no |  | Play it through these: ids from GET /api/devices/{device_id}/speakers, homepods for every HomePod in the house, or everywhere for the other Apple TVs too. Left out: wherever its sound goes now. |

## device_pair_cancel

Takes the PIN off the screen.

|  |  |
|---|---|
| Route | [`POST /api/devices/{device_id}/pair/cancel`](api.md#post-apidevicesdevice_idpaircancel) |
| Read only | no |
| Destructive | no |

**Arguments**

| Field | Type | Required | Limits | Description |
|---|---|---|---|---|
| `device_id` | string | yes |  | The device's id, from GET /api/devices (devices_list over MCP). |

## device_pair_finish

A PIN is good for one try: after a wrong one, start again.

|  |  |
|---|---|
| Route | [`POST /api/devices/{device_id}/pair/finish`](api.md#post-apidevicesdevice_idpairfinish) |
| Read only | no |
| Destructive | no |

**Arguments**

| Field | Type | Required | Limits | Description |
|---|---|---|---|---|
| `device_id` | string | yes |  | The device's id, from GET /api/devices (devices_list over MCP). |
| `pin` | string | yes |  | The digits on the screen. |

## device_pair_start

The Apple TV shows a PIN for about two minutes. Send it to .../pair/finish.

|  |  |
|---|---|
| Route | [`POST /api/devices/{device_id}/pair`](api.md#post-apidevicesdevice_idpair) |
| Read only | no |
| Destructive | no |

**Arguments**

| Field | Type | Required | Limits | Description |
|---|---|---|---|---|
| `device_id` | string | yes |  | The device's id, from GET /api/devices (devices_list over MCP). |
| `protocol` | string | yes | one of `airplay`, `companion` | airplay is the remote, volume and what is playing. companion is apps and typing. |

## device_press

Answers 409, with the reason, when the device is asleep, out of reach or cannot do it right now.

|  |  |
|---|---|
| Route | [`POST /api/devices/{device_id}/press`](api.md#post-apidevicesdevice_idpress) |
| Read only | no |
| Destructive | no |

**Arguments**

| Field | Type | Required | Limits | Description |
|---|---|---|---|---|
| `action` | string | no | one of `tap`, `double`, `hold`; default `tap` | Default tap. double and hold work for the arrows, select, menu and home. |
| `button` | string | yes | one of `up`, `down`, `left`, `right`, `select`, `menu`, `home`, `top_menu`, `play`, `pause`, `play_pause`, `stop`, `next`, `previous`, `skip_forward`, `skip_backward`, `volume_up`, `volume_down`, `mute`, `channel_up`, `channel_down`, `screensaver`, `guide`, `control_center` |  |
| `device_id` | string | yes |  | The device's id, from GET /api/devices (devices_list over MCP). |

## device_queue

The next songs, up to 20, without the one that plays now. Empty when the app keeps no queue. A HomePod playing for an Apple TV does not know it: ask the TV. Answers 409, with the reason, when the device is asleep, out of reach or cannot do it right now.

|  |  |
|---|---|
| Route | [`GET /api/devices/{device_id}/queue`](api.md#get-apidevicesdevice_idqueue) |
| Read only | yes |
| Destructive | no |

**Arguments**

| Field | Type | Required | Limits | Description |
|---|---|---|---|---|
| `device_id` | string | yes |  | The device's id, from GET /api/devices (devices_list over MCP). |

## device_rename

Here, not on the device itself.

|  |  |
|---|---|
| Route | [`POST /api/devices/{device_id}/rename`](api.md#post-apidevicesdevice_idrename) |
| Read only | no |
| Destructive | no |

**Arguments**

| Field | Type | Required | Limits | Description |
|---|---|---|---|---|
| `device_id` | string | yes |  | The device's id, from GET /api/devices (devices_list over MCP). |
| `expect` | string or null | no |  | The name you believe it has: a 409 when it is another by now. |
| `name` | string | yes |  | 1 to 60 characters. |

## device_restore

With its pairing, while the deletion can still be undone.

|  |  |
|---|---|
| Route | [`POST /api/devices/{device_id}/restore`](api.md#post-apidevicesdevice_idrestore) |
| Read only | no |
| Destructive | no |

**Arguments**

| Field | Type | Required | Limits | Description |
|---|---|---|---|---|
| `device_id` | string | yes |  | The device's id, from GET /api/devices (devices_list over MCP). |

## device_scan

It goes on until speed 1 is sent. Where can has scan, which is in Apple's TV app and Tubi: no app was seen to offer other speeds. Answers 409, with the reason, when the device is asleep, out of reach or cannot do it right now.

|  |  |
|---|---|
| Route | [`POST /api/devices/{device_id}/scan`](api.md#post-apidevicesdevice_idscan) |
| Read only | no |
| Destructive | no |

**Arguments**

| Field | Type | Required | Limits | Description |
|---|---|---|---|---|
| `device_id` | string | yes |  | The device's id, from GET /api/devices (devices_list over MCP). |
| `speed` | integer | yes | one of `-96`, `-48`, `-24`, `-8`, `1`, `8`, `24`, `48`, `96` | Times as fast as playing, backward below 0. 1 plays on from there. |

## device_scene

The whole title, with the times each person is on the screen and each song is heard. Only for what Apple's own player shows, and only titles Apple has this for: where scene of the device is not empty. Answers 409, with the reason, when the device is asleep, out of reach or cannot do it right now.

|  |  |
|---|---|
| Route | [`GET /api/devices/{device_id}/scene`](api.md#get-apidevicesdevice_idscene) |
| Read only | yes |
| Destructive | no |

**Arguments**

| Field | Type | Required | Limits | Description |
|---|---|---|---|---|
| `device_id` | string | yes |  | The device's id, from GET /api/devices (devices_list over MCP). |

## device_seek

Answers 409, with the reason, when the device is asleep, out of reach or cannot do it right now.

|  |  |
|---|---|
| Route | [`POST /api/devices/{device_id}/seek`](api.md#post-apidevicesdevice_idseek) |
| Read only | no |
| Destructive | no |

**Arguments**

| Field | Type | Required | Limits | Description |
|---|---|---|---|---|
| `device_id` | string | yes |  | The device's id, from GET /api/devices (devices_list over MCP). |
| `position` | integer | yes | 0 to 86400 | Seconds from the start. |

## device_set_appearance

The Apple TV's own setting, which its apps follow where they have both. Where can has appearance. The TV never says which one is set, so there is no way to ask. Answers 409, with the reason, when the device is asleep, out of reach or cannot do it right now.

|  |  |
|---|---|
| Route | [`POST /api/devices/{device_id}/appearance`](api.md#post-apidevicesdevice_idappearance) |
| Read only | no |
| Destructive | no |

**Arguments**

| Field | Type | Required | Limits | Description |
|---|---|---|---|---|
| `device_id` | string | yes |  | The device's id, from GET /api/devices (devices_list over MCP). |
| `mode` | string | yes | one of `light`, `dark` |  |

## device_set_audio_language

For the title that plays now. Where can has audio_language. Answers 409, with the reason, when the device is asleep, out of reach or cannot do it right now.

|  |  |
|---|---|
| Route | [`POST /api/devices/{device_id}/audio-language`](api.md#post-apidevicesdevice_idaudio-language) |
| Read only | no |
| Destructive | no |

**Arguments**

| Field | Type | Required | Limits | Description |
|---|---|---|---|---|
| `device_id` | string | yes |  | The device's id, from GET /api/devices (devices_list over MCP). |
| `id` | string | yes | 1 to 40 characters | From GET /api/devices/{device_id}/audio-languages. |

## device_set_captions

Changes the Apple TV's own setting, and the captions of what plays now where its app allows it. Where can has captions. Answers 409, with the reason, when the device is asleep, out of reach or cannot do it right now.

|  |  |
|---|---|
| Route | [`POST /api/devices/{device_id}/captions`](api.md#post-apidevicesdevice_idcaptions) |
| Read only | no |
| Destructive | no |

**Arguments**

| Field | Type | Required | Limits | Description |
|---|---|---|---|---|
| `device_id` | string | yes |  | The device's id, from GET /api/devices (devices_list over MCP). |
| `setting` | string | yes | one of `on`, `off`, `auto` | off still shows the captions a film forces, such as for another language. auto leaves it to the TV. |

## device_set_disney_profile

A closed Disney+ asks who is watching before it plays a link. With a profile set, that is answered by itself, on this device only. An open Disney+ does not ask.

|  |  |
|---|---|
| Route | [`POST /api/devices/{device_id}/disney-profile`](api.md#post-apidevicesdevice_iddisney-profile) |
| Read only | no |
| Destructive | no |

**Arguments**

| Field | Type | Required | Limits | Description |
|---|---|---|---|---|
| `device_id` | string | yes |  | The device's id, from GET /api/devices (devices_list over MCP). |
| `profile` | integer | yes | 0 to 7 | 1 is the first from the left, up to 7. 0 leaves it to a person. |

## device_set_enhance_dialogue

Presses the remote's buttons through the sound menu of what plays, as there is no command for it: the answer comes after 10 to 17 seconds, or 6 more right after another press, and nothing else should press buttons on that TV meanwhile. Where can has enhance_dialogue, which is while a film or show plays in Apple's TV app, Tubi or Prime Video. In Prime Video it sets Dialogue Boost: enhance_more is High there, and enhance is Medium. Use it only for one that has the option in its sound menu, which the TV does not say: with any other, or during an ad, the presses choose something else there. Answers 409, with the reason, when the device is asleep, out of reach or cannot do it right now.

|  |  |
|---|---|
| Route | [`POST /api/devices/{device_id}/enhance-dialogue`](api.md#post-apidevicesdevice_idenhance-dialogue) |
| Read only | no |
| Destructive | no |

**Arguments**

| Field | Type | Required | Limits | Description |
|---|---|---|---|---|
| `device_id` | string | yes |  | The device's id, from GET /api/devices (devices_list over MCP). |
| `level` | string | yes | one of `enhance_more`, `enhance`, `off` | In Prime Video: High, Medium and Off. |

## device_set_favorites

For everyone in the house.

|  |  |
|---|---|
| Route | [`POST /api/devices/{device_id}/favorites`](api.md#post-apidevicesdevice_idfavorites) |
| Read only | no |
| Destructive | no |

**Arguments**

| Field | Type | Required | Limits | Description |
|---|---|---|---|---|
| `apps` | array of string | yes |  | App ids, in the order to show them. Up to 24. |
| `device_id` | string | yes |  | The device's id, from GET /api/devices (devices_list over MCP). |

## device_set_noise_control

Where can has noise_control, which is while AirPods are connected to the Apple TV. The TV never says which mode is on, so there is no way to ask. Answers 409, with the reason, when the device is asleep, out of reach or cannot do it right now.

|  |  |
|---|---|
| Route | [`POST /api/devices/{device_id}/noise-control`](api.md#post-apidevicesdevice_idnoise-control) |
| Read only | no |
| Destructive | no |

**Arguments**

| Field | Type | Required | Limits | Description |
|---|---|---|---|---|
| `device_id` | string | yes |  | The device's id, from GET /api/devices (devices_list over MCP). |
| `mode` | string | yes | one of `noise_cancellation`, `transparency`, `automatic`, `off` |  |

## device_set_power

Apple TVs only: a HomePod has no off. Answers 409, with the reason, when the device is asleep, out of reach or cannot do it right now.

|  |  |
|---|---|
| Route | [`POST /api/devices/{device_id}/power`](api.md#post-apidevicesdevice_idpower) |
| Read only | no |
| Destructive | no |

**Arguments**

| Field | Type | Required | Limits | Description |
|---|---|---|---|---|
| `device_id` | string | yes |  | The device's id, from GET /api/devices (devices_list over MCP). |
| `on` | boolean | yes |  |  |

## device_set_reduce_loud_sounds

The Apple TV's own setting. It works in Disney+ and Peacock too, whose players do not show it; other apps with a player of their own may not follow it. Where can has reduce_loud_sounds. The TV never says whether it is on, so there is no way to ask. Answers 409, with the reason, when the device is asleep, out of reach or cannot do it right now.

|  |  |
|---|---|
| Route | [`POST /api/devices/{device_id}/reduce-loud-sounds`](api.md#post-apidevicesdevice_idreduce-loud-sounds) |
| Read only | no |
| Destructive | no |

**Arguments**

| Field | Type | Required | Limits | Description |
|---|---|---|---|---|
| `device_id` | string | yes |  | The device's id, from GET /api/devices (devices_list over MCP). |
| `on` | boolean | yes |  |  |

## device_set_shuffle

For the playlist or album that plays, where can has shuffle. Answers 409, with the reason, when the device is asleep, out of reach or cannot do it right now.

|  |  |
|---|---|
| Route | [`POST /api/devices/{device_id}/shuffle`](api.md#post-apidevicesdevice_idshuffle) |
| Read only | no |
| Destructive | no |

**Arguments**

| Field | Type | Required | Limits | Description |
|---|---|---|---|---|
| `device_id` | string | yes |  | The device's id, from GET /api/devices (devices_list over MCP). |
| `on` | boolean | yes |  |  |

## device_set_soft_sleep

With it on, what plays on this Apple TV fades out over about a second and pauses, and then the TV is switched off. Off is how every device starts. A HomePod's timer is not changed by it.

|  |  |
|---|---|
| Route | [`POST /api/devices/{device_id}/soft-sleep`](api.md#post-apidevicesdevice_idsoft-sleep) |
| Read only | no |
| Destructive | no |

**Arguments**

| Field | Type | Required | Limits | Description |
|---|---|---|---|---|
| `device_id` | string | yes |  | The device's id, from GET /api/devices (devices_list over MCP). |
| `on` | boolean | yes |  |  |

## device_set_speakers

Answers 409, with the reason, when the device is asleep, out of reach or cannot do it right now.

|  |  |
|---|---|
| Route | [`POST /api/devices/{device_id}/speakers`](api.md#post-apidevicesdevice_idspeakers) |
| Read only | no |
| Destructive | no |

**Arguments**

| Field | Type | Required | Limits | Description |
|---|---|---|---|---|
| `device_id` | string | yes |  | The device's id, from GET /api/devices (devices_list over MCP). |
| `speakers` | array of string | yes |  | Their ids: these and nothing else. homepods stands for every HomePod in the house, everywhere for those and every Apple TV. Headphones go by their Bluetooth address, alone, and need not be in the list. |

## device_set_volume

To an exact level. Where can has no set_volume, the volume_up and volume_down buttons may still work. Answers 409, with the reason, when the device is asleep, out of reach or cannot do it right now.

|  |  |
|---|---|
| Route | [`POST /api/devices/{device_id}/volume`](api.md#post-apidevicesdevice_idvolume) |
| Read only | no |
| Destructive | no |

**Arguments**

| Field | Type | Required | Limits | Description |
|---|---|---|---|---|
| `device_id` | string | yes |  | The device's id, from GET /api/devices (devices_list over MCP). |
| `fade` | number | no | 0 to 60 | Seconds to get there. Default 0: at once. Answers right away; another change to the volume ends it. |
| `level` | number | yes | 0 to 100 | 0 to 100. |

## device_sleep_timer

An Apple TV goes to sleep, a HomePod stops playing, within half a minute of the time. One timer per device: a new one replaces it.

|  |  |
|---|---|
| Route | [`POST /api/devices/{device_id}/sleep-timer`](api.md#post-apidevicesdevice_idsleep-timer) |
| Read only | no |
| Destructive | no |

**Arguments**

| Field | Type | Required | Limits | Description |
|---|---|---|---|---|
| `device_id` | string | yes |  | The device's id, from GET /api/devices (devices_list over MCP). |
| `minutes` | integer | yes | 0 to 720 | From now, up to 720. 0 takes the timer away. |

## device_speakers_list

Its own sound, the headphones it knows, the HomePods on the network, and the other Apple TVs. Answers 409, with the reason, when the device is asleep, out of reach or cannot do it right now.

|  |  |
|---|---|
| Route | [`GET /api/devices/{device_id}/speakers`](api.md#get-apidevicesdevice_idspeakers) |
| Read only | no |
| Destructive | no |

**Arguments**

| Field | Type | Required | Limits | Description |
|---|---|---|---|---|
| `device_id` | string | yes |  | The device's id, from GET /api/devices (devices_list over MCP). |

## device_type

Needs the companion pairing, and a text field open on the screen.

|  |  |
|---|---|
| Route | [`POST /api/devices/{device_id}/text`](api.md#post-apidevicesdevice_idtext) |
| Read only | no |
| Destructive | no |

**Arguments**

| Field | Type | Required | Limits | Description |
|---|---|---|---|---|
| `device_id` | string | yes |  | The device's id, from GET /api/devices (devices_list over MCP). |
| `mode` | string | no | one of `set`, `append`, `clear`; default `set` | Default set: in place of what is there. |
| `text` | string | no | at most 1000 characters | Up to 1000 characters. |

## device_up_next

The Up Next list of its Apple TV app, in the TV's order, about 15 at a time: shows and movies from every app that shares what is watched. A streaming app may ask who is watching before it plays. Needs the companion pairing. Answers 409, with the reason, when the device is asleep, out of reach or cannot do it right now.

|  |  |
|---|---|
| Route | [`GET /api/devices/{device_id}/up-next`](api.md#get-apidevicesdevice_idup-next) |
| Read only | yes |
| Destructive | no |

**Arguments**

| Field | Type | Required | Limits | Description |
|---|---|---|---|---|
| `after` | string | no |  | From the page before. Left out: the first page. |
| `device_id` | string | yes |  | The device's id, from GET /api/devices (devices_list over MCP). |

## devices_found

Heard so far: the server listens all the time. Another app's or a neighbor's device is not listed, only Apple TVs and HomePods.

|  |  |
|---|---|
| Route | [`GET /api/devices/found`](api.md#get-apidevicesfound) |
| Read only | yes |
| Destructive | no |

**Arguments**

| Field | Type | Required | Limits | Description |
|---|---|---|---|---|

## devices_list

Every device added, with its state as it is now. Watch the devices topic of GET /api/changes to hear when to ask again.

|  |  |
|---|---|
| Route | [`GET /api/devices`](api.md#get-apidevices) |
| Read only | yes |
| Destructive | no |

**Arguments**

| Field | Type | Required | Limits | Description |
|---|---|---|---|---|

## files_delete

Move one of your files to the bin. It can be restored for ten minutes; after that it is gone. files_restore brings it back.

|  |  |
|---|---|
| Route | [`POST /api/files/{file_id}/delete`](api.md#post-apifilesfile_iddelete) |
| Read only | no |
| Destructive | yes |

**Arguments**

| Field | Type | Required | Limits | Description |
|---|---|---|---|---|
| `file_id` | string | yes |  | The file's id, from GET /api/files (files_list over MCP). |

## files_delete_bulk

Runs files_delete once per item: items holds each call's arguments, shared the arguments they have in common (an item's own win). In order; one failing does not stop the rest, and the reply says how each went. At most 100 items.

|  |  |
|---|---|
| Route | [`POST /api/bulk/files/delete`](api.md#post-apibulkfilesdelete) |
| Read only | no |
| Destructive | yes |

**Arguments**

| Field | Type | Required | Limits | Description |
|---|---|---|---|---|
| `items` | array of object | yes |  | One entry per thing to change: its id, and any field that differs from shared. |
| `items[].file_id` | string | yes |  | The file's id, from GET /api/files (files_list over MCP). |
| `shared` | object | no |  | Fields every item gets, unless the item sets its own. |

## files_download_url

The address of one of your files. GET it over HTTP with the same Authorization: Bearer header this MCP connection uses; the bytes do not come through MCP.

|  |  |
|---|---|
| Route | [`GET /api/files/{file_id}/download`](api.md#get-apifilesfile_iddownload) |
| Read only | yes |
| Destructive | no |

**Arguments**

| Field | Type | Required | Limits | Description |
|---|---|---|---|---|
| `file_id` | string | yes |  | The file's id, from GET /api/files (files_list over MCP). |

## files_finish_upload

Seal an upload once every piece has arrived; the file is then ready to download. Asked again, it answers the same. If pieces are missing it says how many arrived (received).

|  |  |
|---|---|
| Route | [`POST /api/files/{file_id}/finish`](api.md#post-apifilesfile_idfinish) |
| Read only | no |
| Destructive | no |

**Arguments**

| Field | Type | Required | Limits | Description |
|---|---|---|---|---|
| `file_id` | string | yes |  | The file's id, from GET /api/files (files_list over MCP). |

## files_get

One file: its details, and for an unfinished upload how many pieces have arrived (received), which is where to resume.

|  |  |
|---|---|
| Route | [`GET /api/files/{file_id}`](api.md#get-apifilesfile_id) |
| Read only | yes |
| Destructive | no |

**Arguments**

| Field | Type | Required | Limits | Description |
|---|---|---|---|---|
| `file_id` | string | yes |  | The file's id, from GET /api/files (files_list over MCP). |

## files_list

Your uploaded files, a page at a time: id, name, type, size, state (always ready: a file still uploading is not listed) and when. next is the offset of the following page, or null on the last one.

|  |  |
|---|---|
| Route | [`GET /api/files`](api.md#get-apifiles) |
| Read only | yes |
| Destructive | no |

**Arguments**

| Field | Type | Required | Limits | Description |
|---|---|---|---|---|
| `dir` | string | no | one of `asc`, `desc` | Default asc. |
| `limit` | integer | no | 1 to 1000; default `200` | Rows to return. Default 200. |
| `offset` | integer | no | at least 0 | Rows to skip: the next value of the previous page. |
| `q` | string | no |  | Keep files whose name contains this, in any case. |
| `sort` | string | no | one of `name`, `size`, `created_at` | Field to sort the whole list by. Rows without it go last. |

## files_rename

Give one of your files a new name. expect, when given, is the name you think it has now; a rename made meanwhile is refused with the current name.

|  |  |
|---|---|
| Route | [`POST /api/files/{file_id}/rename`](api.md#post-apifilesfile_idrename) |
| Read only | no |
| Destructive | no |

**Arguments**

| Field | Type | Required | Limits | Description |
|---|---|---|---|---|
| `expect` | string or null | no |  | The name you think it has. Answers 409 if it has another. |
| `file_id` | string | yes |  | The file's id, from GET /api/files (files_list over MCP). |
| `name` | string | yes |  | Cleaned like an upload's name. 1-255 bytes. |

## files_restore

Bring back a file you deleted, while it is still in the bin and your storage quota has room.

|  |  |
|---|---|
| Route | [`POST /api/files/{file_id}/restore`](api.md#post-apifilesfile_idrestore) |
| Read only | no |
| Destructive | no |

**Arguments**

| Field | Type | Required | Limits | Description |
|---|---|---|---|---|
| `file_id` | string | yes |  | The file's id, from GET /api/files (files_list over MCP). |

## files_restore_bulk

Runs files_restore once per item: items holds each call's arguments, shared the arguments they have in common (an item's own win). In order; one failing does not stop the rest, and the reply says how each went. At most 100 items.

|  |  |
|---|---|
| Route | [`POST /api/bulk/files/restore`](api.md#post-apibulkfilesrestore) |
| Read only | no |
| Destructive | no |

**Arguments**

| Field | Type | Required | Limits | Description |
|---|---|---|---|---|
| `items` | array of object | yes |  | One entry per thing to change: its id, and any field that differs from shared. |
| `items[].file_id` | string | yes |  | The file's id, from GET /api/files (files_list over MCP). |
| `shared` | object | no |  | Fields every item gets, unless the item sets its own. |

## files_start_upload

Reserve room for a file and get where to send it. The bytes do not go through MCP: POST each piece of chunk_bytes bytes (the last may be shorter), in order from index 0, as the raw body (Content-Type: application/octet-stream) to chunk_url with {index} filled in and the same Authorization: Bearer header this MCP connection uses. curl is a shell recipe that does all of it. Then call files_finish_upload.

|  |  |
|---|---|
| Route | [`POST /api/files`](api.md#post-apifiles) |
| Read only | no |
| Destructive | no |

**Arguments**

| Field | Type | Required | Limits | Description |
|---|---|---|---|---|
| `name` | string | yes |  |  |
| `size` | integer | yes | at least 0 |  |
| `type` | string | no |  | Shown in the list. Downloads are always application/octet-stream. |

## headphones_add

Only needed for a pair no TV here has been heard with: the others are added by themselves. The TV's account has to know them.

|  |  |
|---|---|
| Route | [`POST /api/headphones`](api.md#post-apiheadphones) |
| Read only | no |
| Destructive | no |

**Arguments**

| Field | Type | Required | Limits | Description |
|---|---|---|---|---|
| `address` | string | yes | at most 40 characters | Their Bluetooth address, like 34:0E:22:00:00:01. An iPhone shows it under Settings, Bluetooth, the (i) beside them. |
| `name` | string | yes |  | 1 to 60 characters. The name a TV gives them replaces it. |

## headphones_connect

Takes them from whatever they are connected to, an iPad or iPhone too, and wakes the TV if it sleeps. They have to be out of their case and near it. Answers 409, with the reason, when the device is asleep, out of reach or cannot do it right now.

|  |  |
|---|---|
| Route | [`POST /api/headphones/{headphones_id}/connect`](api.md#post-apiheadphonesheadphones_idconnect) |
| Read only | no |
| Destructive | no |

**Arguments**

| Field | Type | Required | Limits | Description |
|---|---|---|---|---|
| `device_id` | string | no |  | The Apple TV. Left out: the one they belong to. |
| `headphones_id` | string | yes |  | Their id, from GET /api/headphones (headphones_list over MCP). |

## headphones_disconnect

The TV goes back to its own sound. They are not brought back until they are connected again, or that TV turns on.

|  |  |
|---|---|
| Route | [`POST /api/headphones/{headphones_id}/disconnect`](api.md#post-apiheadphonesheadphones_iddisconnect) |
| Read only | no |
| Destructive | no |

**Arguments**

| Field | Type | Required | Limits | Description |
|---|---|---|---|---|
| `headphones_id` | string | yes |  | Their id, from GET /api/headphones (headphones_list over MCP). |

## headphones_forget

They are added again the next time a TV here is heard with them. They can be put back for a few minutes.

|  |  |
|---|---|
| Route | [`POST /api/headphones/{headphones_id}/delete`](api.md#post-apiheadphonesheadphones_iddelete) |
| Read only | no |
| Destructive | yes |

**Arguments**

| Field | Type | Required | Limits | Description |
|---|---|---|---|---|
| `headphones_id` | string | yes |  | Their id, from GET /api/headphones (headphones_list over MCP). |

## headphones_list

Every pair an Apple TV here was heard with, and the ones added by address. The devices topic of GET /api/changes says when to ask again.

|  |  |
|---|---|
| Route | [`GET /api/headphones`](api.md#get-apiheadphones) |
| Read only | yes |
| Destructive | no |

**Arguments**

| Field | Type | Required | Limits | Description |
|---|---|---|---|---|

## headphones_restore

Ones forgotten in the last few minutes, with their settings.

|  |  |
|---|---|
| Route | [`POST /api/headphones/{headphones_id}/restore`](api.md#post-apiheadphonesheadphones_idrestore) |
| Read only | no |
| Destructive | no |

**Arguments**

| Field | Type | Required | Limits | Description |
|---|---|---|---|---|
| `headphones_id` | string | yes |  | Their id, from GET /api/headphones (headphones_list over MCP). |

## headphones_update

Every setting is replaced by what you send.

|  |  |
|---|---|
| Route | [`POST /api/headphones/{headphones_id}`](api.md#post-apiheadphonesheadphones_id) |
| Read only | no |
| Destructive | no |

**Arguments**

| Field | Type | Required | Limits | Description |
|---|---|---|---|---|
| `automations` | boolean | no | default `true` | Whether their coming and going sets off automations. |
| `bring_back` | boolean | no |  | Connect them again when they leave it for another device. |
| `device_id` | string | no |  | The Apple TV they belong to. The next three need one. |
| `enabled` | boolean | yes |  | Whether the app may connect them without a press. |
| `headphones_id` | string | yes |  | Their id, from GET /api/headphones (headphones_list over MCP). |
| `limit` | integer | no | 1 to 10; default `3` | 1 to 10 connections in 5 minutes, then nothing by itself for 10 minutes. |
| `on_play` | boolean | no |  | Connect them when something starts playing on it. |
| `on_power` | boolean | no |  | Connect them when that TV turns on. |
| `version` | integer or null | no |  | The version you were looking at: a 409 when somebody changed it since. Left out, the edit goes through. |

## history_delete

It can be put back for a few minutes.

|  |  |
|---|---|
| Route | [`POST /api/history/{entry_id}/delete`](api.md#post-apihistoryentry_iddelete) |
| Read only | no |
| Destructive | yes |

**Arguments**

| Field | Type | Required | Limits | Description |
|---|---|---|---|---|
| `entry_id` | string | yes |  | The entry's id, from GET /api/history (history_list over MCP). |

## history_delete_bulk

Runs history_delete once per item: items holds each call's arguments, shared the arguments they have in common (an item's own win). In order; one failing does not stop the rest, and the reply says how each went. At most 100 items.

|  |  |
|---|---|
| Route | [`POST /api/bulk/history/delete`](api.md#post-apibulkhistorydelete) |
| Read only | no |
| Destructive | yes |

**Arguments**

| Field | Type | Required | Limits | Description |
|---|---|---|---|---|
| `items` | array of object | yes |  | One entry per thing to change: its id, and any field that differs from shared. |
| `items[].entry_id` | string | yes |  | The entry's id, from GET /api/history (history_list over MCP). |
| `shared` | object | no |  | Fields every item gets, unless the item sets its own. |

## history_list

One entry per title per sitting. Kept for history.retention_days.

|  |  |
|---|---|
| Route | [`GET /api/history`](api.md#get-apihistory) |
| Read only | yes |
| Destructive | no |

**Arguments**

| Field | Type | Required | Limits | Description |
|---|---|---|---|---|
| `device_id` | string | no |  | Only this device's. |
| `dir` | string | no | one of `asc`, `desc` | Default asc. |
| `limit` | integer | no | 1 to 1000; default `200` | Rows to return. Default 200. |
| `offset` | integer | no | at least 0 | Rows to skip: the next value of the previous page. |
| `q` | string | no |  | Only entries with this in the title, artist, series or app. |
| `sort` | string | no | one of `title`, `app_name`, `device_name`, `seconds`, `started_at` | Default: the latest first. |

## history_restore

One deleted in the last few minutes.

|  |  |
|---|---|
| Route | [`POST /api/history/{entry_id}/restore`](api.md#post-apihistoryentry_idrestore) |
| Read only | no |
| Destructive | no |

**Arguments**

| Field | Type | Required | Limits | Description |
|---|---|---|---|---|
| `entry_id` | string | yes |  | The entry's id, from GET /api/history (history_list over MCP). |

## history_restore_bulk

Runs history_restore once per item: items holds each call's arguments, shared the arguments they have in common (an item's own win). In order; one failing does not stop the rest, and the reply says how each went. At most 100 items.

|  |  |
|---|---|
| Route | [`POST /api/bulk/history/restore`](api.md#post-apibulkhistoryrestore) |
| Read only | no |
| Destructive | no |

**Arguments**

| Field | Type | Required | Limits | Description |
|---|---|---|---|---|
| `items` | array of object | yes |  | One entry per thing to change: its id, and any field that differs from shared. |
| `items[].entry_id` | string | yes |  | The entry's id, from GET /api/history (history_list over MCP). |
| `shared` | object | no |  | Fields every item gets, unless the item sets its own. |

## label_my_session

Give one of your devices a name (at most 80 characters; empty clears it). expect, when given, is the name you think it has now.

|  |  |
|---|---|
| Route | [`POST /api/account/sessions/{session_id}/label`](api.md#post-apiaccountsessionssession_idlabel) |
| Read only | no |
| Destructive | no |

**Arguments**

| Field | Type | Required | Limits | Description |
|---|---|---|---|---|
| `expect` | string or null | no |  | The name you think it has. Answers 409 if it has another. |
| `label` | string | yes | at most 80 characters | At most 80 characters. |
| `session_id` | string | yes |  | The device's id, from GET /api/account/sessions or GET /api/admin/users/{user_id}/sessions (list_my_sessions or admin_list_user_sessions over MCP). |

## list_my_sessions

Where your account is signed in, a page at a time: id, when it started and was last seen, the browser, and the name you gave it. Through an API key no device is current. next is the offset of the following page, or null on the last one.

|  |  |
|---|---|
| Route | [`GET /api/account/sessions`](api.md#get-apiaccountsessions) |
| Read only | yes |
| Destructive | no |

**Arguments**

| Field | Type | Required | Limits | Description |
|---|---|---|---|---|
| `limit` | integer | no | 1 to 1000; default `200` | Rows to return. Default 200. |
| `offset` | integer | no | at least 0 | Rows to skip: the next value of the previous page. |

## list_team

People with an active account, a page at a time: id and display name. Use the id wherever another tool asks for a user. next is the offset of the following page, or null on the last one.

|  |  |
|---|---|
| Route | [`GET /api/team`](api.md#get-apiteam) |
| Read only | yes |
| Destructive | no |

**Arguments**

| Field | Type | Required | Limits | Description |
|---|---|---|---|---|
| `limit` | integer | no | 1 to 1000; default `200` | Rows to return. Default 200. |
| `offset` | integer | no | at least 0 | Rows to skip: the next value of the previous page. |

## mint_api_key

Makes an agent key: acts as the same account as the calling key, an hour by default (expires_in_minutes, 1-1440, never past the calling key's expiry), with the calling key's role or a lower one. Use it to call this HTTP API directly, with Authorization: Bearer <credential>, for bulk work, large data or a route that has no MCP tool. It is revoked with the calling key, cannot make agent keys itself, and a key holds at most 5 live ones. Answers the key and its credential (shown only now), the server's base_url, the API reference's address and the address that revokes it.

|  |  |
|---|---|
| Route | [`POST /api/keys/self/mint`](api.md#post-apikeysselfmint) |
| Read only | no |
| Destructive | no |

**Arguments**

| Field | Type | Required | Limits | Description |
|---|---|---|---|---|
| `expires_in_minutes` | integer or null | no | 1 to 1440 | 1-1440 (24 hours). Default 60. Never later than the calling key's own expiry. |
| `name` | string | no | at most 80 characters | A label for the key list. Default: Agent key. |
| `role` | string | no | one of `admin`, `user`, `viewer` | Default: the calling key's role. May be lower, never higher. |

## my_storage

How many bytes your files use, and your quota (files.quota_bytes_per_user, always above 0).

|  |  |
|---|---|
| Route | [`GET /api/account/storage`](api.md#get-apiaccountstorage) |
| Read only | yes |
| Destructive | no |

**Arguments**

| Field | Type | Required | Limits | Description |
|---|---|---|---|---|

## rename_account

Change your own display name (1-80 characters). expect, when given, is the name you think it has now; if someone changed it meanwhile the rename is refused with the current name, so nothing is overwritten unseen.

|  |  |
|---|---|
| Route | [`POST /api/account/rename`](api.md#post-apiaccountrename) |
| Read only | no |
| Destructive | no |

**Arguments**

| Field | Type | Required | Limits | Description |
|---|---|---|---|---|
| `display_name` | string | yes | 1 to 80 characters |  |
| `expect` | string or null | no |  |  |

## revoke_my_other_sessions

End every session your account has: through an API key there is no current device to keep, so every browser signs in again. API keys keep working. Answers with how many were removed.

|  |  |
|---|---|
| Route | [`POST /api/account/sessions/revoke-others`](api.md#post-apiaccountsessionsrevoke-others) |
| Read only | no |
| Destructive | yes |

**Arguments**

| Field | Type | Required | Limits | Description |
|---|---|---|---|---|

## revoke_my_session

End one of your signed-in sessions; that browser has to sign in again.

|  |  |
|---|---|
| Route | [`POST /api/account/sessions/{session_id}/revoke`](api.md#post-apiaccountsessionssession_idrevoke) |
| Read only | no |
| Destructive | yes |

**Arguments**

| Field | Type | Required | Limits | Description |
|---|---|---|---|---|
| `session_id` | string | yes |  | The device's id, from GET /api/account/sessions or GET /api/admin/users/{user_id}/sessions (list_my_sessions or admin_list_user_sessions over MCP). |

## revoke_my_session_bulk

Runs revoke_my_session once per item: items holds each call's arguments, shared the arguments they have in common (an item's own win). In order; one failing does not stop the rest, and the reply says how each went. At most 100 items.

|  |  |
|---|---|
| Route | [`POST /api/bulk/account/sessions/revoke`](api.md#post-apibulkaccountsessionsrevoke) |
| Read only | no |
| Destructive | yes |

**Arguments**

| Field | Type | Required | Limits | Description |
|---|---|---|---|---|
| `items` | array of object | yes |  | One entry per thing to change: its id, and any field that differs from shared. |
| `items[].session_id` | string | yes |  | The device's id, from GET /api/account/sessions or GET /api/admin/users/{user_id}/sessions (list_my_sessions or admin_list_user_sessions over MCP). |
| `shared` | object | no |  | Fields every item gets, unless the item sets its own. |

## scene_create

A button for several steps: open an app, set the volume, wait, press.

|  |  |
|---|---|
| Route | [`POST /api/scenes`](api.md#post-apiscenes) |
| Read only | no |
| Destructive | no |

**Arguments**

| Field | Type | Required | Limits | Description |
|---|---|---|---|---|
| `device_id` | string | no |  | The device its steps are for when they name none. |
| `icon` | string | no | one of `film`, `tv`, `moon-stars`, `sun`, `music-note-beamed`, `controller`, `cup-hot`, `headphones`, `volume-mute`, `power`, `house`, `stars`; default `film` |  |
| `name` | string | yes |  | 1 to 60 characters. |
| `steps` | array of object | yes |  | 1 to 30, done in order. One that fails ends it. |
| `steps[].action` | string | no | one of `tap`, `double`, `hold` | press: default tap. |
| `steps[].app` | string | no |  | app: an app's id, or a link one opens. |
| `steps[].button` | string | no | one of `up`, `down`, `left`, `right`, `select`, `menu`, `home`, `top_menu`, `play`, `pause`, `play_pause`, `stop`, `next`, `previous`, `skip_forward`, `skip_backward`, `volume_up`, `volume_down`, `mute`, `channel_up`, `channel_down`, `screensaver`, `guide`, `control_center` | press: which one. |
| `steps[].device_id` | string | no |  | The device to do it on. Left out: the one the scene is run on, or the one that set the automation off. |
| `steps[].fade` | number | no |  | volume: seconds to get there, up to 60. Left out: at once. |
| `steps[].level` | number | no |  | volume: 0 to 100. |
| `steps[].message` | string | no |  | webhook: sent with the automation.fired event. Not inside a scene. |
| `steps[].mode` | string | no | one of `light`, `dark` | appearance: how the Apple TV's screens look. |
| `steps[].on` | boolean | no |  | power: on or off. |
| `steps[].scene_id` | string | no |  | scene: whose steps to do. Not inside a scene. |
| `steps[].seconds` | number | no |  | wait: up to 120 in all. |
| `steps[].speakers` | array of string | no |  | speakers: what the Apple TV plays through, by the ids from GET /api/devices/{device_id}/speakers. |
| `steps[].text` | string | no |  | siri: what to ask the Apple TV's Siri, such as: Play Yesterday by The Beatles. |
| `steps[].type` | string | yes | one of `press`, `app`, `volume`, `speakers`, `power`, `appearance`, `siri`, `wait`, `scene`, `webhook` |  |

## scene_delete

A schedule or automation that runs it stops working. It can be put back for a few minutes.

|  |  |
|---|---|
| Route | [`POST /api/scenes/{scene_id}/delete`](api.md#post-apiscenesscene_iddelete) |
| Read only | no |
| Destructive | yes |

**Arguments**

| Field | Type | Required | Limits | Description |
|---|---|---|---|---|
| `scene_id` | string | yes |  | The scene's id, from GET /api/scenes (scenes_list over MCP). |

## scene_restore

One deleted in the last few minutes.

|  |  |
|---|---|
| Route | [`POST /api/scenes/{scene_id}/restore`](api.md#post-apiscenesscene_idrestore) |
| Read only | no |
| Destructive | no |

**Arguments**

| Field | Type | Required | Limits | Description |
|---|---|---|---|---|
| `scene_id` | string | yes |  | The scene's id, from GET /api/scenes (scenes_list over MCP). |

## scene_run

Answers how it went if it is over within a few seconds, and otherwise that it is running.

|  |  |
|---|---|
| Route | [`POST /api/scenes/{scene_id}/run`](api.md#post-apiscenesscene_idrun) |
| Read only | no |
| Destructive | no |

**Arguments**

| Field | Type | Required | Limits | Description |
|---|---|---|---|---|
| `device_id` | string | no |  | Run it here instead of on the scene's own device. Steps that name a device keep to it. |
| `scene_id` | string | yes |  | The scene's id, from GET /api/scenes (scenes_list over MCP). |

## scene_update

Everything about it is replaced by what you send.

|  |  |
|---|---|
| Route | [`POST /api/scenes/{scene_id}`](api.md#post-apiscenesscene_id) |
| Read only | no |
| Destructive | no |

**Arguments**

| Field | Type | Required | Limits | Description |
|---|---|---|---|---|
| `device_id` | string | no |  | The device its steps are for when they name none. |
| `icon` | string | no | one of `film`, `tv`, `moon-stars`, `sun`, `music-note-beamed`, `controller`, `cup-hot`, `headphones`, `volume-mute`, `power`, `house`, `stars`; default `film` |  |
| `name` | string | yes |  | 1 to 60 characters. |
| `scene_id` | string | yes |  | The scene's id, from GET /api/scenes (scenes_list over MCP). |
| `steps` | array of object | yes |  | 1 to 30, done in order. One that fails ends it. |
| `steps[].action` | string | no | one of `tap`, `double`, `hold` | press: default tap. |
| `steps[].app` | string | no |  | app: an app's id, or a link one opens. |
| `steps[].button` | string | no | one of `up`, `down`, `left`, `right`, `select`, `menu`, `home`, `top_menu`, `play`, `pause`, `play_pause`, `stop`, `next`, `previous`, `skip_forward`, `skip_backward`, `volume_up`, `volume_down`, `mute`, `channel_up`, `channel_down`, `screensaver`, `guide`, `control_center` | press: which one. |
| `steps[].device_id` | string | no |  | The device to do it on. Left out: the one the scene is run on, or the one that set the automation off. |
| `steps[].fade` | number | no |  | volume: seconds to get there, up to 60. Left out: at once. |
| `steps[].level` | number | no |  | volume: 0 to 100. |
| `steps[].message` | string | no |  | webhook: sent with the automation.fired event. Not inside a scene. |
| `steps[].mode` | string | no | one of `light`, `dark` | appearance: how the Apple TV's screens look. |
| `steps[].on` | boolean | no |  | power: on or off. |
| `steps[].scene_id` | string | no |  | scene: whose steps to do. Not inside a scene. |
| `steps[].seconds` | number | no |  | wait: up to 120 in all. |
| `steps[].speakers` | array of string | no |  | speakers: what the Apple TV plays through, by the ids from GET /api/devices/{device_id}/speakers. |
| `steps[].text` | string | no |  | siri: what to ask the Apple TV's Siri, such as: Play Yesterday by The Beatles. |
| `steps[].type` | string | yes | one of `press`, `app`, `volume`, `speakers`, `power`, `appearance`, `siri`, `wait`, `scene`, `webhook` |  |
| `version` | integer or null | no |  | The version you were looking at: a 409 when somebody changed it since. Left out, the edit goes through. |

## scenes_list

Steps with a name, run with one press.

|  |  |
|---|---|
| Route | [`GET /api/scenes`](api.md#get-apiscenes) |
| Read only | yes |
| Destructive | no |

**Arguments**

| Field | Type | Required | Limits | Description |
|---|---|---|---|---|

## schedule_create

Weekly, with days and time, or once, with at. It starts within half a minute of its time. One that is more than 10 minutes late, because the server was not running, is skipped.

|  |  |
|---|---|
| Route | [`POST /api/schedules`](api.md#post-apischedules) |
| Read only | no |
| Destructive | no |

**Arguments**

| Field | Type | Required | Limits | Description |
|---|---|---|---|---|
| `at` | string | no |  | Or the one moment it runs, as an ISO date and time. Without an offset it is in zone. |
| `days` | array of integer | no |  | 0 is Monday, 6 is Sunday. |
| `enabled` | boolean | no | default `true` |  |
| `name` | string | yes |  | 1 to 60 characters. |
| `steps` | array of object | yes |  | 1 to 30, done in order. One that fails ends it. |
| `steps[].action` | string | no | one of `tap`, `double`, `hold` | press: default tap. |
| `steps[].app` | string | no |  | app: an app's id, or a link one opens. |
| `steps[].button` | string | no | one of `up`, `down`, `left`, `right`, `select`, `menu`, `home`, `top_menu`, `play`, `pause`, `play_pause`, `stop`, `next`, `previous`, `skip_forward`, `skip_backward`, `volume_up`, `volume_down`, `mute`, `channel_up`, `channel_down`, `screensaver`, `guide`, `control_center` | press: which one. |
| `steps[].device_id` | string | no |  | The device to do it on. Left out: the one the scene is run on, or the one that set the automation off. |
| `steps[].fade` | number | no |  | volume: seconds to get there, up to 60. Left out: at once. |
| `steps[].level` | number | no |  | volume: 0 to 100. |
| `steps[].message` | string | no |  | webhook: sent with the automation.fired event. Not inside a scene. |
| `steps[].mode` | string | no | one of `light`, `dark` | appearance: how the Apple TV's screens look. |
| `steps[].on` | boolean | no |  | power: on or off. |
| `steps[].scene_id` | string | no |  | scene: whose steps to do. Not inside a scene. |
| `steps[].seconds` | number | no |  | wait: up to 120 in all. |
| `steps[].speakers` | array of string | no |  | speakers: what the Apple TV plays through, by the ids from GET /api/devices/{device_id}/speakers. |
| `steps[].text` | string | no |  | siri: what to ask the Apple TV's Siri, such as: Play Yesterday by The Beatles. |
| `steps[].type` | string | yes | one of `press`, `app`, `volume`, `speakers`, `power`, `appearance`, `siri`, `wait`, `scene`, `webhook` |  |
| `time` | string | no |  | Like 21:30, as a clock in zone shows it. |
| `zone` | string | yes |  | An IANA time zone, like America/New_York. |

## schedule_delete

It can be put back for a few minutes.

|  |  |
|---|---|
| Route | [`POST /api/schedules/{schedule_id}/delete`](api.md#post-apischedulesschedule_iddelete) |
| Read only | no |
| Destructive | yes |

**Arguments**

| Field | Type | Required | Limits | Description |
|---|---|---|---|---|
| `schedule_id` | string | yes |  | The schedule's id, from GET /api/schedules (schedules_list over MCP). |

## schedule_restore

One deleted in the last few minutes. What it missed meanwhile stays missed.

|  |  |
|---|---|
| Route | [`POST /api/schedules/{schedule_id}/restore`](api.md#post-apischedulesschedule_idrestore) |
| Read only | no |
| Destructive | no |

**Arguments**

| Field | Type | Required | Limits | Description |
|---|---|---|---|---|
| `schedule_id` | string | yes |  | The schedule's id, from GET /api/schedules (schedules_list over MCP). |

## schedule_update

Everything about it is replaced by what you send.

|  |  |
|---|---|
| Route | [`POST /api/schedules/{schedule_id}`](api.md#post-apischedulesschedule_id) |
| Read only | no |
| Destructive | no |

**Arguments**

| Field | Type | Required | Limits | Description |
|---|---|---|---|---|
| `at` | string | no |  | Or the one moment it runs, as an ISO date and time. Without an offset it is in zone. |
| `days` | array of integer | no |  | 0 is Monday, 6 is Sunday. |
| `enabled` | boolean | no | default `true` |  |
| `name` | string | yes |  | 1 to 60 characters. |
| `schedule_id` | string | yes |  | The schedule's id, from GET /api/schedules (schedules_list over MCP). |
| `steps` | array of object | yes |  | 1 to 30, done in order. One that fails ends it. |
| `steps[].action` | string | no | one of `tap`, `double`, `hold` | press: default tap. |
| `steps[].app` | string | no |  | app: an app's id, or a link one opens. |
| `steps[].button` | string | no | one of `up`, `down`, `left`, `right`, `select`, `menu`, `home`, `top_menu`, `play`, `pause`, `play_pause`, `stop`, `next`, `previous`, `skip_forward`, `skip_backward`, `volume_up`, `volume_down`, `mute`, `channel_up`, `channel_down`, `screensaver`, `guide`, `control_center` | press: which one. |
| `steps[].device_id` | string | no |  | The device to do it on. Left out: the one the scene is run on, or the one that set the automation off. |
| `steps[].fade` | number | no |  | volume: seconds to get there, up to 60. Left out: at once. |
| `steps[].level` | number | no |  | volume: 0 to 100. |
| `steps[].message` | string | no |  | webhook: sent with the automation.fired event. Not inside a scene. |
| `steps[].mode` | string | no | one of `light`, `dark` | appearance: how the Apple TV's screens look. |
| `steps[].on` | boolean | no |  | power: on or off. |
| `steps[].scene_id` | string | no |  | scene: whose steps to do. Not inside a scene. |
| `steps[].seconds` | number | no |  | wait: up to 120 in all. |
| `steps[].speakers` | array of string | no |  | speakers: what the Apple TV plays through, by the ids from GET /api/devices/{device_id}/speakers. |
| `steps[].text` | string | no |  | siri: what to ask the Apple TV's Siri, such as: Play Yesterday by The Beatles. |
| `steps[].type` | string | yes | one of `press`, `app`, `volume`, `speakers`, `power`, `appearance`, `siri`, `wait`, `scene`, `webhook` |  |
| `time` | string | no |  | Like 21:30, as a clock in zone shows it. |
| `version` | integer or null | no |  | The version you were looking at: a 409 when somebody changed it since. Left out, the edit goes through. |
| `zone` | string | yes |  | An IANA time zone, like America/New_York. |

## schedules_list

Sleep timers are among them, with sleep set.

|  |  |
|---|---|
| Route | [`GET /api/schedules`](api.md#get-apischedules) |
| Read only | yes |
| Destructive | no |

**Arguments**

| Field | Type | Required | Limits | Description |
|---|---|---|---|---|

## set_default_device

The Apple TV picked for you when you open a link. Yours alone: others keep their own. GET /api/me shows it.

|  |  |
|---|---|
| Route | [`POST /api/account/default-device`](api.md#post-apiaccountdefault-device) |
| Read only | no |
| Destructive | no |

**Arguments**

| Field | Type | Required | Limits | Description |
|---|---|---|---|---|
| `device_id` | string | yes |  | An Apple TV's id. Empty: the newest one, whichever that is. |

## set_shortcuts

Replace your changed keyboard shortcuts: action name to binding, such as "search": "Mod+K" (Mod is Cmd on a Mac, Ctrl elsewhere). Send the whole set; an empty binding switches a key off, and {} puts every key back to its default. whoami shows the current set.

|  |  |
|---|---|
| Route | [`POST /api/account/shortcuts`](api.md#post-apiaccountshortcuts) |
| Read only | no |
| Destructive | no |

**Arguments**

| Field | Type | Required | Limits | Description |
|---|---|---|---|---|
| `shortcuts` | map of string | yes |  | Action name to binding, such as "search": "Mod+K". Mod is Cmd on a Mac and Ctrl elsewhere. Only changed shortcuts are listed; an empty binding switches that key off. Replaces the whole set; {} puts every key back to its default. |

## set_theme

Switch to another theme from your list (or the defaults), by its id.

|  |  |
|---|---|
| Route | [`POST /api/account/theme`](api.md#post-apiaccounttheme) |
| Read only | no |
| Destructive | no |

**Arguments**

| Field | Type | Required | Limits | Description |
|---|---|---|---|---|
| `theme_id` | string | yes |  | A theme's id. Empty for the first in the list. |

## set_themes

Replace your whole list of color themes (1 to 40) and pick the one you use. themes: null goes back to following the app's defaults. A theme is the Theme schema in the API reference (config/api.json): id, name, mode light|dark, accent, second, and optional colors as #rrggbb. whoami shows the current list.

|  |  |
|---|---|
| Route | [`POST /api/account/themes`](api.md#post-apiaccountthemes) |
| Read only | no |
| Destructive | no |

**Arguments**

| Field | Type | Required | Limits | Description |
|---|---|---|---|---|
| `builtins` | integer | no |  | Which built-in themes this list has seen: the highest since in Theme.builtIn (static/js/theme.js) when it was saved. Built-in themes added after that join the list the browser shows. Left out: 0, the first ones. |
| `theme_id` | string | no |  | The theme you use. |
| `themes` | array of object or null | no |  | Your whole list, 1 to 40 themes. null goes back to following the app's defaults. |
| `themes[].accent` | string | yes |  | The main color: what you can press. |
| `themes[].background` | string | no |  | The page. Left out: the mode's own. |
| `themes[].button` | object or null | no |  | How the theme's buttons look. A choice left out is the default (rounded, normal, raised, normal). |
| `themes[].button.case` | string | no | one of `normal`, `upper` |  |
| `themes[].button.depth` | string | no | one of `flat`, `raised`, `glossy` |  |
| `themes[].button.shape` | string | no | one of `square`, `soft`, `rounded`, `pill` |  |
| `themes[].button.weight` | string | no | one of `normal`, `medium`, `bold` |  |
| `themes[].dark` | object or null | no |  | A light theme's colors for dark mode, kept while it is light. Switching the theme to dark swaps them in. A light theme's light (or a dark theme's dark) is dropped. |
| `themes[].dark.accent` | string | yes |  | The main color: what you can press. |
| `themes[].dark.background` | string | no |  | The page. Left out: the mode's own. |
| `themes[].dark.overrides` | map of string | no |  | Worked-out colors replaced by name: text, accent, accentFg, accentText, second, secondFg, secondText, link, navLink, background, surface, nested, chrome, bar (the bar across the top), barText, info, infoBorder, border, rowOdd and rowEven (alternating table rows), and for each button variant V (Secondary, Success, Danger, Warning, Info, Light, Dark) btnV, btnVFg and btnVText. Leaving one out puts the readable color back. |
| `themes[].dark.second` | string | yes |  | Says where you are: active nav item, headings, info. |
| `themes[].dark.surface` | string | no |  | Cards. Left out: the mode's own. |
| `themes[].id` | string | yes |  | Lower-case letters, digits, - and _, up to 32. |
| `themes[].light` | object or null | no |  | A dark theme's colors for light mode, kept while it is dark. Switching the theme to light swaps them in. |
| `themes[].light.accent` | string | yes |  | The main color: what you can press. |
| `themes[].light.background` | string | no |  | The page. Left out: the mode's own. |
| `themes[].light.overrides` | map of string | no |  | Worked-out colors replaced by name: text, accent, accentFg, accentText, second, secondFg, secondText, link, navLink, background, surface, nested, chrome, bar (the bar across the top), barText, info, infoBorder, border, rowOdd and rowEven (alternating table rows), and for each button variant V (Secondary, Success, Danger, Warning, Info, Light, Dark) btnV, btnVFg and btnVText. Leaving one out puts the readable color back. |
| `themes[].light.second` | string | yes |  | Says where you are: active nav item, headings, info. |
| `themes[].light.surface` | string | no |  | Cards. Left out: the mode's own. |
| `themes[].mode` | string | yes | one of `light`, `dark` |  |
| `themes[].name` | string | yes |  | 1 to 60 characters. |
| `themes[].overrides` | map of string | no |  | Worked-out colors replaced by name: text, accent, accentFg, accentText, second, secondFg, secondText, link, navLink, background, surface, nested, chrome, bar (the bar across the top), barText, info, infoBorder, border, rowOdd and rowEven (alternating table rows), and for each button variant V (Secondary, Success, Danger, Warning, Info, Light, Dark) btnV, btnVFg and btnVText. Leaving one out puts the readable color back. |
| `themes[].second` | string | yes |  | Says where you are: active nav item, headings, info. |
| `themes[].surface` | string | no |  | Cards. Left out: the mode's own. |

## tcm_films

The list changes all the time. It is kept for an hour, and the last one is given while TCM does not answer. Answers 409 when there is none yet.

|  |  |
|---|---|
| Route | [`GET /api/tcm/films`](api.md#get-apitcmfilms) |
| Read only | yes |
| Destructive | no |

**Arguments**

| Field | Type | Required | Limits | Description |
|---|---|---|---|---|
| `genre` | string | no |  | Keep films of this genre, in any case: Comedy, Noir, Western. |
| `q` | string | no |  | Keep films whose title contains this, in any case. |
| `sort` | string | no | one of `recently_added`, `expiring_soon`, `new_to_old`, `old_to_new`, `a_to_z`, `z_to_a`; default `recently_added` | The same orders as the TCM app's menu, which opens with recently_added. |

## whoami

The account this API key belongs to, the role it acts with (role -- never higher than the key's own scope), and the account's own role.

|  |  |
|---|---|
| Route | [`GET /api/me`](api.md#get-apime) |
| Read only | yes |
| Destructive | no |

**Arguments**

| Field | Type | Required | Limits | Description |
|---|---|---|---|---|

## HTTP only

Routes an API key may call that have no tool, and why.

| Route | Why |
|---|---|
| [`GET /api/admin/users/{user_id}/keys`](api.md#get-apiadminusersuser_idkeys) | Manages API keys, which no MCP tool does. |
| [`GET /api/api.json`](api.md#get-apiapijson) | The API reference itself; GET /api/mcp.json is the MCP one. |
| [`GET /api/api.md`](api.md#get-apiapimd) | The API reference itself, for people; GET /api/api.json is the same as JSON. |
| [`GET /api/devices/{device_id}/artwork`](api.md#get-apidevicesdevice_idartwork) | A picture: its bytes do not belong in an MCP message. GET it with the same key. |
| [`GET /api/devices/{device_id}/up-next/{item_id}/picture`](api.md#get-apidevicesdevice_idup-nextitem_idpicture) | A picture: its bytes do not belong in an MCP message. GET it with the same key. |
| [`GET /api/mcp.json`](api.md#get-apimcpjson) | The MCP reference itself; tools/list gives the same list. |
| [`GET /api/mcp.md`](api.md#get-apimcpmd) | The MCP reference itself, for people; tools/list gives the same list. |
| [`GET /api/owner/instances`](api.md#get-apiownerinstances) | For ProjectPortal's control key, which calls the HTTP API; an MCP connection works inside one instance. |
| [`GET /metrics`](api.md#get-metrics) | Scraped by Prometheus over HTTP. |
| [`POST /api/admin/keys/{key_id}/revoke`](api.md#post-apiadminkeyskey_idrevoke) | Manages API keys, which no MCP tool does. |
| [`POST /api/admin/users/{user_id}/export`](api.md#post-apiadminusersuser_idexport) | a transfer bundle is a binary stream |
| [`POST /api/admin/users/{user_id}/import`](api.md#post-apiadminusersuser_idimport) | a transfer bundle is a binary stream |
| [`POST /api/admin/users/{user_id}/keys`](api.md#post-apiadminusersuser_idkeys) | Makes an API key, which no MCP tool does. |
| [`POST /api/files/{file_id}/chunks/{index}`](api.md#post-apifilesfile_idchunksindex) | File bytes: MCP messages are JSON, and clients cap their size. files_start_upload says where to send each piece, with the same key. |
| [`POST /api/keys/self/revoke`](api.md#post-apikeysselfrevoke) | Revokes the calling key: over MCP it would end the connection's own key. |
| [`POST /api/keys/self/rotate`](api.md#post-apikeysselfrotate) | Makes an API key's credential, which no MCP tool does. |
| [`POST /api/logout`](api.md#post-apilogout) | Ends a browser session; a key has none to end. |
| [`POST /api/logs/events`](api.md#post-apilogsevents) | The browser's own activity reports (track.js), not an action. |
| [`POST /api/owner/instances`](api.md#post-apiownerinstances) | For ProjectPortal's control key, which calls the HTTP API; an MCP connection works inside one instance. |
| [`POST /api/owner/instances/{iid}/admins`](api.md#post-apiownerinstancesiidadmins) | For ProjectPortal's control key, which calls the HTTP API; an MCP connection works inside one instance. |
| [`POST /api/owner/instances/{iid}/rename`](api.md#post-apiownerinstancesiidrename) | For ProjectPortal's control key, which calls the HTTP API; an MCP connection works inside one instance. |
| [`POST /api/owner/instances/{iid}/users/{user_id}/move`](api.md#post-apiownerinstancesiidusersuser_idmove) | For ProjectPortal's control key, which calls the HTTP API; an MCP connection works inside one instance. |
| [`POST /api/portal/owner-login-link`](api.md#post-apiportalowner-login-link) | ProjectPortal's own call: a way in as the owner is never an agent's tool. |
| [`POST /mcp`](api.md#post-mcp) | The MCP endpoint itself. |
