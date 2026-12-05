# דרישות החנויות – מצב נכון ל־5 בדצמבר 2026

> הדרישות משתנות כמה פעמים בשנה. לפני כל הגשה, בדקו שוב את הדפים הרשמיים שמקושרים כאן.

## Apple App Store

| דרישה | מצב בפרויקט |
|---|---|
| מ־28 באפריל 2026 כל העלאה ל־App Store Connect חייבת להיבנות עם Xcode 26 ומעלה ו־iOS 26 SDK ([Apple – Upcoming Requirements](https://developer.apple.com/news/upcoming-requirements/?id=02032026a)) | ✅ Capacitor 9 דורש Xcode 27 ומעלה |
| מ־1 במאי 2024 חובה להצהיר על סיבות לשימוש ב־"required reason APIs" ב־Privacy Manifest (אותו מקור) | ✅ `ios/App/App/PrivacyInfo.xcprivacy`: UserDefaults עם סיבה CA92.1 (‏@capacitor/preferences), ללא מעקב וללא איסוף מידע |
| שאלון סיווג הגיל המעודכן (דרגות 13+/16+/18+). חובה לענות כדי להגיש ([Apple – Age Rating Updates](https://developer.apple.com/support/upcoming-requirements/requirement-20260131a)). מ־16 בנובמבר 2026 נוספו שאלות חדשות (למשל שיתוף מיקום), שכל האפליקציות צריכות להשלים עד 12 בינואר 2027 ([Apple News](https://developer.apple.com/news/?id=yxkh08us)) | ⬜ למלא ב־App Store Connect. התשובות לאפליקציה הזו: "לא" לכל הסעיפים, ולכן הסיווג הצפוי הוא 4+ |
| מדיניות פרטיות (קישור) ו־Support URL | ⬜ טיוטה ב־`store/privacy-policy.*` |
| App Privacy ("nutrition label") | ⬜ לבחור **Data Not Collected** |
| הצהרת הצפנה | ✅ `ITSAppUsesNonExemptEncryption = NO` ב־Info.plist, כך ש־App Store Connect לא ישאל בכל העלאה |
| הנחיה 4.2 – Minimum Functionality (אפליקציה שהיא רק "עטיפה" לאתר עלולה להידחות) | ✅ האפליקציה עובדת עצמאית ובלי אינטרנט, עם תוכן ארוז, שמירת מצב מקומית ותכונות לימוד. בהערות לבודק כדאי לציין שהיא פועלת אופליין לגמרי |
| הנחיה 5.2 – קניין רוחני | ⚠️ תמונות וטקסטים, ראו `CONTENT-RIGHTS.md` |
| צילומי מסך: iPhone 6.9" (חובה); iPad 13" (רק אם האפליקציה תומכת ב־iPad) | 🟡 טיוטות ב־`store/screenshots/` |
| הפצה באיחוד האירופי: הצהרת Trader / Non-trader לפי ה־DSA ב־App Store Connect | ⬜ למלא בהגדרות החשבון |

## Google Play

| דרישה | מצב בפרויקט |
|---|---|
| מ־31 באוגוסט 2026 אפליקציות חדשות ועדכונים חייבים לטרגט Android 16 (API 36) ומעלה (Play Console Help: *Target API level requirements*) | ✅ targetSdk = compileSdk = 37 (Capacitor 9), minSdk 26 (Android 8) |
| חשבון מפתח **אישי** שנפתח אחרי 13 בנובמבר 2023: חובה להריץ בדיקה סגורה (closed test) עם 12 בודקים לפחות, שנשארים רשומים 14 יום ברציפות, לפני שאפשר לבקש גישה ל־Production ([Play Console Help](https://support.google.com/googleplay/android-developer/answer/14151465)) | ⬜ לתכנן לפחות שבועיים. חשבון ארגוני פטור מהדרישה |
| פורמט העלאה: Android App Bundle (AAB), חתום במפתח העלאה; Play App Signing | ✅ `npm run android:aab` וחתימה דרך `android/keystore.properties` |
| Data safety | ⬜ לסמן: לא נאסף ולא משותף מידע |
| מדיניות פרטיות (קישור) – חובה לכל האפליקציות | ⬜ טיוטה ב־`store/privacy-policy.*` |
| סיווג תוכן (שאלון IARC), קהל יעד, הצהרת פרסומות ("אין"), גישה לאפליקציה ("ללא הגבלה") | ⬜ למלא ב־Play Console |
| אייקון 512×512, feature graphic בגודל 1024×500, לפחות 2 צילומי מסך (יחס של 2:1 לכל היותר) | 🟡 `store/graphics/`, `store/screenshots/android-phone/` |
| הרשאות: רק מה שנדרש | ✅ רק INTERNET (הרשאה רגילה, בלי בקשה מהמשתמש), שמגיעה עם WebView |

## Capacitor 9 – גרסאות כלים ([Capacitor – Support Policy](https://capacitorjs.com/docs/main/reference/support-policy), [Updating to 9.0](https://capacitorjs.com/docs/next/updating/9-0))

Node 24+ · Xcode 27+ · Android Studio 2026.1.4+ · iOS 16+ · Android 8.0 (API 26)+ · AGP 9.4.1 / Gradle 9.8.2.
Capacitor 9 נמצאת בתמיכה פעילה. Capacitor 8 עברה לתחזוקה עד 30 במאי 2027.
