[app]
title        = libanogs Converter
package.name = libanogsconverter
package.domain = com.rkzkee

source.dir  = .
source.include_exts = py,png,jpg,kv,atlas

version = 1.0.0

requirements = python3,kivy

orientation = portrait

android.permissions = READ_EXTERNAL_STORAGE,WRITE_EXTERNAL_STORAGE

android.api    = 33
android.minapi = 21
android.ndk    = 25b
android.archs  = arm64-v8a

android.allow_backup = False

fullscreen = 0

[buildozer]
log_level = 2
warn_on_root = 0
