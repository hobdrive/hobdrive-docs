---
lang: en
title: Backups and moving to a new device
---

[English](backups.md) · [Русский](../ru/backups.md)

# Backups and moving to a new device

Open **Settings** and choose **Backups** under **Data Management**. Before changing phones, make a full backup. It includes your vehicle profiles, settings, fill-ups, events, maintenance plans and trip recordings still on the device. It also includes monitoring rules and history, chart sets, saved diagnostic recordings and custom ECU XML.

On the new phone, you can [import a saved ZIP](#zip-transfer) or [restore from the cloud on first launch](#first-launch).

## Which copy to use

- **A copy on this device** is a ZIP file. You can keep copies from different dates and transfer them between devices. No cloud licence is required.
- **A full manual copy in the cloud** saves the same data on the hobDrive server under your cloud licence ID. Use it to move to a new phone without transferring a file yourself. Each new manual copy replaces the previous one for that ID.
- **A copy from cloud analytics** is created automatically after the service builds a report from uploaded data. It is stored separately and can recover settings, vehicle profiles, fill-ups and cumulative readings that reached the service. Choose a full copy to transfer raw trip and sensor recordings. [Set up cloud analytics](statistics.md)

**Moving Your Screen from hobDrive 1.9.29.** On the old phone, open **Your Screen → Export XML** and save the exported text. On the new phone, open **Import XML** in the same editor and paste the text. Version 1.9.29 stores this screen separately from its local and cloud backups. [Main screen settings](screen-settings.md)

If both devices support backing up the editor screen, a new full backup on the old phone will transfer its title, grid, sensors and gauge appearance. To check a local ZIP, look for `user1.layout` at the top level. Keep the exported XML until you see your screen on the new phone.

## Save a ZIP and move it to another phone
{: #zip-transfer }

1. On the old phone, tap **Create a copy on this device**. A dated entry with the archive size appears under **On this device**.
2. Tap the entry, then **Share the file**. Use the system share menu to save the ZIP outside hobDrive or send it to the new phone. Do this before uninstalling hobDrive from the old device.
3. On the new phone, open **Settings → Backups**, tap **Import ZIP backup** and select the ZIP as it is. hobDrive checks the archive and opens its details. Your data changes only when you confirm the restore.

![Buttons to create or import a ZIP, with a saved copy in the list below](images/backups/local.webp){: width="415" }

*Tap an entry under “On this device” to share or restore it. The screenshots show the Mac Catalyst build with sample data.*

## Save a full copy in the cloud

On the old phone, scroll down the **Backups** page to **In the cloud**. Tap **Create a cloud copy**, confirm replacement of the previous manual copy and wait for **“A full manual copy was saved in the cloud.”** Cloud backup access is sufficient. You can leave automatic analytics uploads turned off.

If you see **Set up cloud access** in place of the create and restore buttons, open it and check the **Cloud licence ID**. If an ID is already in use, tap the licence status below the cloud buttons to see it. If the new phone shows a different ID, choose **Enter a different licence ID**, enter the ID from the old phone and tap **Apply ID**.

![Cloud section with create and restore buttons and access to the licence settings](images/backups/cloud.webp){: width="415" }

*Use “Create a cloud copy” on the device with the data you want to keep. On the new phone, choose “Restore from the cloud”.*

## Restore from the cloud on first launch
{: #first-launch }

When hobDrive starts with an empty local profile, it checks the cloud if it has an internet connection and recognises a supported licence ID. If it finds a copy, the **Restore from the cloud** screen opens.

Choose a source. When both are available, **Full manual copy** is marked **Recommended**. Check the date and size. If there is no manual copy, choose **Copy from cloud analytics** to recover the data available from your uploads.

![The source picker offers a full manual copy and a copy from cloud analytics](images/backups/sources.webp){: width="415" }

*This example shows both sources. The app lists only the copies it finds.*

To decide later, use **Back**. If the prompt did not appear or you already have trips on the device, open **Settings → Backups → Restore from the cloud**. When only one archive is found here, its details open directly. If no copies are found, check the internet connection and the licence ID used on the old phone. If you have the ZIP, you can import it offline.

## Check the backup contents

To restore a copy already saved on this phone, choose its date under **On this device**. On the **Backup contents** screen, check the last trip date, total distance and fuel used to identify the archive you want. Use **Back** to leave the preview without replacing data.

![Local backup details showing the last trip, mileage, restore button and sharing option](images/backups/contents.webp){: width="400" }

*In this example, the total distance of 16,879 km helps identify the vehicle. “Share the file” is available for local copies.*

### Confirm the restore

Tap **Restore this copy**, then **Replace data and restore**. hobDrive checks the archive and saves a safety copy of your current data. Data in the archive replaces matching data on the device. If an older ZIP lacks the editor screen file, hobDrive keeps the layout already on the phone.

Wait for the completion message and reopen hobDrive if prompted. To return to the state just before the restore, open **On this device**, select the **Safety copy** with the corresponding time and restore it in the same way.

## Technical reference for manual file transfers

To copy individual files by hand, close hobDrive first and keep the original filenames and folder structure. Common items in the user folder include the following.

- `config.xml` holds the main settings, `user.vehicles` the vehicle profiles and `persistent.data` the cumulative readings.
- `user.events` holds fill-ups and events, including completed maintenance. `user.service-plans` holds maintenance plans.
- `user1.layout` holds the screen from the built-in editor, `user.layout` holds hand-written screens and `user.gauge` holds gauge settings. For a backup created with 1.9.29, keep a separate copy of `user1.layout` or export the screen as XML.
- `track/`, `track0/`, `track1/` and other numbered folders hold raw trip recordings. `track_gen/` holds generated statistics. You can rebuild the report from restored recordings.
- `monitoring/` and `monitoring.sqlite` hold monitoring rules and history. `diag-charts/` holds chart sets and diagnostic recordings. `user.ecuxml` is the custom ECU definition. ZIP backups created by the app are in `backups/`.

### Where to find the user folder

- **Android.** With external storage, paths from version 1.6.16 onwards start with `/storage/emulated/0/Android/data/`. The rest of the path is `hobdrive.android/files/hobdrive` for the full version or `hobdrivedemo.android/files/hobd` for the demo. Access to `Android/data` varies by device. Older installations may use `/sdcard/hobdrive` or `/sdcard/hobd`.
- **iOS.** Connect the device to a computer. Open it in Finder on a Mac or Apple Devices on Windows, then choose **Files** and select hobDrive to see the contents of its `Documents` folder. [File sharing with a computer](https://support.apple.com/en-gb/119585)
- **Classic Windows version.** Look in the program folder for the user files.

[Video in Russian showing manual file transfer from an older Android version](https://storage.yandexcloud.net/hd-downloads/help/hobdrive-copy-settings-from-demo-ru.webm)

### Installing skins by hand

Extract the skin into an `override` or `override-name` subfolder inside the user folder. For example, `override-my-skin/` may contain `user.layout` and an `images/` folder. Preserve the package’s internal structure. On Android from version 1.6.29, setting the advanced `override-by-user` option to `true` gives user resources priority when replacing built-in resources. Ready-made panels can also be installed from within the app. [Layouts, screens and DashKits](layouts.md)
