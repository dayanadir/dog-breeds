# גזעי כלבים – כרטיסיות לימוד

לימוד ושינון של 101 גזעי כלבים ב־8 קבוצות: רואים תמונה, מנחשים וחושפים את המידע. כולל הגרלה בלי חזרות, בחירה מרובה של קבוצות וקבוצות אישיות.

אותו קוד משמש שלושה מוצרים:

| מוצר | איך הוא נבנה |
|---|---|
| **אתר** – https://dayanadir.github.io/dog-breeds/ | GitHub Pages מגיש את הקבצים ישירות משורש המאגר. **אין שלב בנייה**, וההגדרות לא השתנו |
| **אפליקציית iOS** (`ios/`) | [Capacitor 9](https://capacitorjs.com) אורז את אותם קבצים לתוך האפליקציה |
| **אפליקציית Android** (`android/`) | כנ"ל |

האפליקציות **עצמאיות לגמרי**: כל ה־HTML, ה־JS, התמונות, הפונטים והנתונים ארוזים בתוכן. הן לא טוענות את האתר, עובדות בלי אינטרנט מהפתיחה הראשונה, ואין בהן שרת, חשבון, פרסומות או מעקב.

---

## מבנה הפרויקט

```
index.html            האפליקציה כולה (HTML/CSS/JS). משותף לאתר ולאפליקציות
data.js               נתוני הגזעים והקבוצות
storage.js            שכבת אחסון: localStorage באתר, Capacitor Preferences באפליקציה
native.js             חיבור לאפליקציה (כפתור חזרה ב־Android ועוד). לא עושה כלום באתר
img/                  תמונות הגזעים (185 קבצים, 8.8MB)
fonts/                Heebo + Frank Ruhl Libre, מקומיים (בלי Google Fonts)
manifest.webmanifest, icon-*.png   קבצי האתר (ללא שינוי)

app.config.json       ★ שם האפליקציה, מזהה, גרסה ומספר Build. מקור יחיד
capacitor.config.json הגדרות Capacitor (appId/appName מתעדכנים אוטומטית מ־app.config.json)
package.json          תלויות ופקודות npm
android/              פרויקט Android Studio
ios/                  פרויקט Xcode (Swift Package Manager)
assets/               מקורות לאייקון ולמסך הפתיחה (mark.svg) ותמונות המקור לכלי האייקונים
scripts/              סקריפטים לבנייה, הגדרות, גרסאות, פונטים וגרפיקה
store/                חומרים לחנויות: מדיניות פרטיות, תיאורים, דרישות, בדיקת זכויות, גרפיקה
tests/                בדיקות דפדפן אוטומטיות (Playwright)
www/                  (נוצר אוטומטית, לא נשמר ב־git) החבילה שנארזת באפליקציה
```

`www/` נוצר מקבצי השורש בפקודה `npm run web:build`. לכן אין שכפול קוד: משנים את `index.html` או `data.js` בשורש, והשינוי מגיע גם לאתר (אחרי push) וגם לאפליקציות (אחרי `npm run sync`).

---

## 1. דרישות מוקדמות

| כלי | גרסה | בשביל |
|---|---|---|
| [Node.js](https://nodejs.org) | **24 ומעלה** | הכול |
| Xcode (Mac בלבד) | **27 ומעלה**, כולל Command Line Tools | iOS |
| Android Studio | **2026.1.4 ומעלה**, עם Android SDK 37 | Android |
| JDK | 21 (מגיע עם Android Studio) | Android |
| Python 3 + Playwright | לא חובה | בדיקות אוטומטיות ויצירת גרפיקה |

אין צורך ב־CocoaPods, כי הפרויקט משתמש ב־Swift Package Manager.

## 2. התקנה

```bash
git clone https://github.com/dayanadir/dog-breeds.git
cd dog-breeds
npm install
```

## 3. הרצת האתר בסביבת פיתוח

```bash
npm run dev        # האתר משורש המאגר, בדיוק כמו ב־GitHub Pages → http://localhost:8080
npm run dev:app    # בונה את www/ ומגיש את מה שייארז באפליקציה → http://localhost:8080
```

## 4. בניית האפליקציה וסנכרון עם Capacitor

אחרי **כל שינוי** בקוד, בנתונים, בתמונות או ב־`app.config.json`:

```bash
npm run sync           # שתי הפלטפורמות
npm run sync:ios       # רק iOS
npm run sync:android   # רק Android
```

`sync` מבצע שלושה שלבים:

1. מעדכן שם, מזהה וגרסה בפרויקטים הנייטיביים לפי `app.config.json` (`npm run native:config`).
2. בונה את `www/` ומוודא שהחבילה עובדת אופליין (`npm run web:build`). הבנייה נכשלת אם חסרה תמונה או פונט, או אם יש הפניה לכתובת חיצונית.
3. מעתיק את `www/` לפרויקטים ומעדכן את הפלאגינים (`cap sync`).

## 5. הרצה בסימולטור או במכשיר

**iOS**

```bash
npm run open:ios       # פותח את ios/App/App.xcodeproj ב־Xcode
npm run run:ios        # סנכרון והרצה בסימולטור או מכשיר לבחירה
```

בפעם הראשונה: ב־Xcode → פרויקט **App** → Target **App** → *Signing & Capabilities* → בחרו **Team** (חשבון Apple). להרצה על iPhone פיזי: חברו בכבל, הפעילו *Developer Mode* במכשיר ובחרו אותו כיעד ב־Xcode.

**Android**

```bash
npm run open:android   # פותח את android/ ב־Android Studio (המתינו לסיום Gradle Sync)
npm run run:android    # סנכרון והרצה באמולטור או מכשיר לבחירה
```

למכשיר פיזי: *הגדרות → מידע על הטלפון →* הקישו 7 פעמים על *מספר Build*, ואז *אפשרויות למפתחים → ניפוי באגים ב־USB*.

> **בדיקת מצב טיסה:** התקינו, הפעילו מצב טיסה, **ואז** פתחו את האפליקציה בפעם הראשונה. הכול אמור לעבוד: תמונות, פונטים, הגרלה, קבוצות ושמירה.

## 6. שם, מזהה וגרסה – `app.config.json`

```json
{
  "appId": "io.github.dayanadir.dogbreeds",
  "appName": "גזעי כלבים",
  "version": "1.0.0",
  "build": 1,
  "backgroundColor": "#F5F6F2"
}
```

* **appId** – מזהה ייחודי בשתי החנויות (Bundle ID / Application ID). **אחרי פרסום ראשון אי אפשר לשנות אותו**, כי שינוי יוצר אפליקציה חדשה. אם יש לכם דומיין, אפשר להחליף לפני הפרסום, למשל `com.yourdomain.dogbreeds`.
* **appName** – השם שמופיע מתחת לאייקון.
* **version** – הגרסה שמוצגת למשתמשים (`CFBundleShortVersionString` / `versionName`).
* **build** – מספר שלם שחייב לעלות בכל העלאה לחנות (`CFBundleVersion` / `versionCode`).

אחרי עריכה ידנית: `npm run sync`. ב־Android, `build.gradle` קורא את הקובץ ישירות.

## 7. עדכון גרסאות

```bash
npm run version:bump -- patch   # 1.0.0 → 1.0.1, וה־build עולה ב־1
npm run version:bump -- minor   # 1.0.0 → 1.1.0
npm run version:bump -- major   # 1.0.0 → 2.0.0
npm run version:bump -- build   # אותה גרסה, build+1 (העלאה חוזרת)
npm run sync
git commit -am "Release 1.0.1" && git tag v1.0.1
```

אחר כך בונים ומעלים לפי סעיפים 8–9.

## 8. Android – APK ו־AAB, חתימה והפצה

### מפתח העלאה (פעם אחת בלבד)

```bash
cd android
keytool -genkeypair -v -keystore dogbreeds-upload.jks -alias upload -keyalg RSA -keysize 2048 -validity 10000
cp keystore.properties.example keystore.properties   # ומלאו את הסיסמאות
```

`*.jks` ו־`keystore.properties` לא נשמרים ב־git (מוגדר ב־`.gitignore`). **גבו אותם במקום בטוח**: בלעדיהם אי אפשר לחתום עדכונים. ב־Google Play מומלץ להשתמש ב־**Play App Signing** (ברירת המחדל): Google מחזיקה במפתח החתימה הסופי, והמפתח שלכם משמש רק להעלאה, כך שאפשר לאפס אותו אם הוא אובד.

### בנייה

```bash
npm run android:aab        # → android/app/build/outputs/bundle/release/app-release.aab   (להעלאה ל־Google Play)
npm run android:apk        # → android/app/build/outputs/apk/release/app-release.apk      (התקנה ישירה / בדיקות)
npm run android:apk:debug  # → android/app/build/outputs/apk/debug/app-debug.apk          (ללא חתימת שחרור)
```

ב־Windows: `cd android && gradlew.bat bundleRelease`. אפשר גם דרך Android Studio: *Build → Generate Signed App Bundle / APK*. גרסת Release עוברת הקטנה (R8, ‏`minifyEnabled true`).

## 9. iOS – Archive, חתימה והפצה

דורש מנוי ב־[Apple Developer Program](https://developer.apple.com/programs/) ו־Team שמוגדר ב־Xcode (סעיף 5).

**דרך Xcode (מומלץ):** `npm run sync:ios`, ואז `npm run open:ios` → יעד **Any iOS Device (arm64)** → *Product → Archive*. בחלון Organizer שנפתח: *Distribute App → App Store Connect → Upload*. החתימה אוטומטית.

**משורת הפקודה:**

```bash
npm run ios:archive   # → build/ios/App.xcarchive
npm run ios:export    # → build/ios/export/App.ipa (לפי ios/ExportOptions.plist)
```

את קובץ ה־`.ipa` מעלים דרך אפליקציית **Transporter** או דרך Xcode Organizer.

## 10. הגשה לחנויות

לפני הכול, עברו על `store/STORE-REQUIREMENTS.md` (הדרישות העדכניות עם קישורים) ועל **`store/CONTENT-RIGHTS.md`**: יש לבדוק את הזכויות על תמונות הגזעים לפני פרסום.

### App Store (Apple)

1. ב־[App Store Connect](https://appstoreconnect.apple.com): *Apps → + → New App*. בחרו Bundle ID = `appId`, שפה ראשית: עברית.
2. מלאו את התיאורים מ־`store/listing.md`, צילומי מסך מ־`store/screenshots/` (או צילומים חדשים מהסימולטור), קטגוריה Education, מדיניות פרטיות ו־Support URL.
3. *App Privacy* → **Data Not Collected**. *Age Rating* → מלאו את השאלון (צפוי 4+).
4. העלו Build (סעיף 9). אחרי עיבוד של כמה דקות, הוא יופיע תחת TestFlight. מומלץ לבדוק דרך TestFlight על מכשיר.
5. בחרו את ה־Build בגרסה ושלחו לבדיקה (*Add for Review → Submit*). בהערות לבודק אפשר לכתוב: "Fully offline flashcard app; no login required".

### Google Play

1. ב־[Play Console](https://play.google.com/console): *Create app* (שם, שפת ברירת מחדל עברית, App, Free).
2. *Store listing*: טקסטים מ־`store/listing.md`, אייקון `store/graphics/play-icon-512.png`, ‏feature graphic ‏`store/graphics/feature-graphic.png` וצילומי מסך מ־`store/screenshots/android-phone/`.
3. *App content*: מדיניות פרטיות, Ads = No, ‏App access = all functionality available, ‏Content rating (שאלון IARC), ‏Target audience, ‏**Data safety = No data collected / shared**.
4. העלו את ה־AAB ל־*Testing → Closed testing*. **בחשבון אישי חדש חובה שלפחות 12 בודקים יישארו רשומים 14 יום ברציפות לפני שאפשר לבקש גישה ל־Production.**
5. אחרי האישור: *Production → Create release* → העלאה או קידום של ה־AAB → שליחה לבדיקה.

### עדכונים עתידיים

`npm run version:bump -- patch`, ‏`npm run sync`, בדיקות, ואז בנייה (`npm run android:aab` / Archive ב־Xcode), העלאה ושליחה לבדיקה. האתר מתעדכן כרגיל עם `git push`.

## 11. אייקון ומסך פתיחה

המקור הוא `assets/source/mark.svg` (כרטיסיות לימוד, פני כלב וסימנייה בצבע הקבוצות האישיות). אחרי שינוי:

```bash
npm run assets:render     # SVG → assets/*.png (Python + Playwright)
npm run assets:generate   # כל הגדלים לשתי הפלטפורמות (@capacitor/assets)
npm run sync
```

## 12. שמירת נתונים

`storage.js` מספק ממשק אחד (`AppStorage.getItem` / `setItem`):

* **באתר**: `localStorage`, כמו קודם. המפתחות (`dogs-study-v1`, `dogs-custom-groups-v1`) והנתונים הקיימים לא השתנו.
* **באפליקציה**: [Capacitor Preferences](https://capacitorjs.com/docs/apis/preferences) (UserDefaults ב־iOS, SharedPreferences ב־Android). המידע נשמר גם אחרי סגירה מלאה, הפעלה מחדש של המכשיר ועדכון האפליקציה. הערכים נטענים לזיכרון לפני שהאפליקציה עולה, והכתיבה מתבצעת ברקע ובסדר הנכון.
* **תאימות**: אם בהפעלה הראשונה של האפליקציה יש נתונים ב־`localStorage` של אותו WebView, הם מיובאים ל־Preferences ולא נמחקים. **נתוני האתר בדפדפן לא עוברים לאפליקציה**, כי מדובר בשתי סביבות אחסון נפרדות.
* אם Preferences לא זמין, האפליקציה עולה בכל זאת ומשתמשת ב־localStorage.

## 13. בדיקות

```bash
pip install playwright && python3 -m playwright install chromium   # פעם אחת
npm run test:web
```

הבדיקות מריצות את כל התרחישים על **האתר** (שורש המאגר) ועל **חבילת האפליקציה** (`www/`):

* ניווט, הגרלה ללא חזרות, בחירה מרובה של קבוצות, קבוצות אישיות ומקרי קצה;
* "מצב טיסה" (חסימה ורישום של כל בקשה חיצונית);
* נתיב האחסון הנייטיבי עם Capacitor מדומה: שמירה ב־Preferences, שחזור אחרי מחיקת ה־WebView, ייבוא נתונים קיימים ומצב תקלה;
* כפתור החזרה ב־Android;
* תשעה גדלי מסך;
* RTL.

אפשר להגדיר `CHROME_PATH` כדי להשתמש ב־Chrome מותקן.

## 14. האתר הקיים

* GitHub Pages ממשיך להגיש את שורש הענף `main` כמו קודם. אין צורך בבנייה, וההגדרות והכתובת לא השתנו.
* האתר טוען עכשיו את הפונטים מהתיקייה `fonts/` במקום מ־Google Fonts: אותם פונטים, בלי בקשות לשרתים חיצוניים.
* התיקיות `android/`, ‏`ios/`, ‏`store/` ו־`scripts/` נגישות גם הן דרך Pages כקבצים סטטיים. זה לא משפיע על האתר.
* לפריסה ב־Vercel: Import של המאגר ב־https://vercel.com/new (Framework: Other, Output Directory: `.`).

## 15. פתרון בעיות

| בעיה | פתרון |
|---|---|
| `npm install` או `cap` נכשלים | ודאו `node -v` ≥ 24 |
| השינויים לא מופיעים באפליקציה | `npm run sync` (או `sync:ios` / `sync:android`) ואז הרצה מחדש |
| Xcode: "Signing requires a development team" | Target App → Signing & Capabilities → Team |
| Xcode: חבילות SPM לא נטענות | *File → Packages → Reset Package Caches*, וודאו ש־`npm install` רץ (החבילות נטענות מ־`node_modules`) |
| Android: Gradle sync נכשל | Android Studio ‏2026.1.4 ומעלה, JDK 21, ‏SDK Platform 37 מותקן ב־SDK Manager |
| `android:aab` נבנה בלי חתימה | חסר `android/keystore.properties` (סעיף 8) |
| להגביל ל־iPhone בלבד (בלי צילומי מסך ל־iPad) | Xcode → Target App → General → Supported Destinations: הסירו את iPad (‏`TARGETED_DEVICE_FAMILY = 1`) |
