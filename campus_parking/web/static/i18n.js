/* Smart Campus Parking - Arabic translation layer.
   The UI is written in English. tr() maps a piece of English text to Arabic when the
   Arabic language is selected; app.js calls it for every text node it creates, so the
   views themselves do not change. Fixed texts live in AR, texts that contain values
   (names, numbers, dates) are matched by PATTERNS. Unknown text is returned unchanged,
   which keeps user data such as plates, names and e-mails as they were typed. */
'use strict';

const AR = {
  // ------------------------------------------------------------ brand + navigation
  'Smart Campus Parking': 'الموقف الجامعي الذكي',
  'Features': 'المزايا', 'How it works': 'طريقة العمل', 'Roles': 'الأدوار', 'Rules': 'القواعد',
  'Gate simulator': 'محاكي البوابة', 'Sign in': 'تسجيل الدخول', 'Sign out': 'تسجيل الخروج',
  'Open dashboard': 'افتح لوحة التحكم', 'Dashboard': 'لوحة التحكم', 'Home': 'الرئيسية',
  'Back to home': 'العودة للرئيسية', 'Main': 'القائمة الرئيسية', 'Sections': 'الأقسام',
  'Workspace': 'مساحة العمل', 'Tools': 'الأدوات', 'Language': 'اللغة',
  'Overview': 'نظرة عامة', 'Vehicles': 'المركبات', 'Permits': 'التصاريح', 'Fines': 'الغرامات',
  'Visitor passes': 'تصاريح الزوار', 'Availability': 'الأماكن المتاحة', 'Notifications': 'الإشعارات',
  'Log violation': 'تسجيل مخالفة', 'My reports': 'بلاغاتي', 'Permit requests': 'طلبات التصاريح',
  'Appeals': 'التظلمات', 'Zones': 'المناطق', 'Reports': 'التقارير', 'Gate control': 'التحكم في البوابات',
  'Maintenance': 'الصيانة',

  // ------------------------------------------------------------ roles
  'Student': 'طالب', 'Faculty / Staff': 'هيئة التدريس / موظف', 'Security Officer': 'ضابط أمن',
  'Parking Admin': 'مدير المواقف', 'IT Admin': 'مدير تقنية المعلومات',
  'Faculty staff': 'هيئة التدريس / موظف', 'Security officer': 'ضابط أمن', 'Parking admin': 'مدير المواقف', 'It admin': 'مدير تقنية المعلومات',

  // ------------------------------------------------------------ shared words
  'Loading...': 'جارٍ التحميل...', 'Try again': 'حاول مرة أخرى', 'Cancel': 'إلغاء', 'Close': 'إغلاق',
  'Refresh': 'تحديث', 'Details': 'التفاصيل', 'View all': 'عرض الكل', 'Save': 'حفظ', 'Manage': 'إدارة',
  'EGP': 'جنيه', 'None': 'لا يوجد', 'Not specified': 'غير محدد',
  'Plate': 'اللوحة', 'Vehicle': 'المركبة', 'Permit': 'التصريح', 'Location': 'المكان', 'Zone': 'المنطقة',
  'Status': 'الحالة', 'Requested': 'تاريخ الطلب', 'Valid until': 'صالح حتى', 'Violation': 'المخالفة',
  'Amount': 'المبلغ', 'Due': 'تاريخ الاستحقاق', 'Visitor': 'زائر', 'Valid': 'الصلاحية', 'Accepts': 'يقبل',
  'Gates': 'البوابات', 'Gate': 'البوابة', 'Occupied': 'مشغول', 'Free': 'متاح', 'Capacity': 'السعة',
  'When': 'الوقت', 'Photo': 'الصورة', 'Record': 'السجل', 'Fine': 'الغرامة', 'Fine status': 'حالة الغرامة',
  'Method': 'الطريقة', 'Decision': 'القرار', 'Type': 'النوع', 'Count': 'العدد', 'Camera': 'الكاميرا',
  'Barrier': 'الحاجز', 'Time': 'الوقت', 'Event': 'الحدث', 'Plate / token': 'اللوحة / الرمز',
  'Email': 'البريد الإلكتروني', 'Password': 'كلمة المرور', 'Reason': 'السبب', 'From': 'من', 'To': 'إلى',
  'Logged': 'وقت التسجيل', 'Appealed': 'وقت التظلم', 'Occupancy': 'الإشغال',
  'Jan': 'يناير', 'Feb': 'فبراير', 'Mar': 'مارس', 'Apr': 'أبريل', 'May': 'مايو', 'Jun': 'يونيو',
  'Jul': 'يوليو', 'Aug': 'أغسطس', 'Sep': 'سبتمبر', 'Oct': 'أكتوبر', 'Nov': 'نوفمبر', 'Dec': 'ديسمبر',

  // ------------------------------------------------------------ statuses and enum values
  'Active': 'ساري', 'Pending': 'قيد المراجعة', 'Rejected': 'مرفوض', 'Expired': 'منتهي', 'Suspended': 'موقوف',
  'Revoked': 'ملغى', 'Recorded': 'مسجلة', 'Unregistered vehicle': 'مركبة غير مسجلة', 'Unpaid': 'غير مدفوعة',
  'Payment pending': 'الدفع قيد التنفيذ', 'Paid': 'مدفوعة', 'Overdue': 'متأخرة', 'Under appeal': 'قيد التظلم',
  'Waived': 'معفاة', 'Accepted': 'مقبول', 'Confirmed': 'مؤكد', 'Failed': 'فشل', 'Used': 'مستخدم',
  'Cancelled': 'ملغى', 'Granted': 'مسموح', 'Denied': 'مرفوض', 'Closed': 'مغلق', 'Open': 'مفتوح',
  'Wrong zone': 'الوقوف في منطقة خاطئة', 'Expired permit': 'تصريح منتهي', 'No permit': 'بدون تصريح',
  'Blocking gate or fire lane': 'سد بوابة أو ممر الطوارئ', 'Disabled spot misuse': 'استخدام مكان ذوي الهمم',
  'Online': 'تعمل', 'Offline': 'متوقفة', 'Responsive': 'يستجيب', 'Not responding': 'لا يستجيب',
  'LPR': 'قراءة اللوحة', 'QR': 'رمز QR', 'Manual override': 'فتح يدوي',
  'On campus': 'داخل الحرم', 'Not on campus': 'خارج الحرم',
  'Appeal accepted': 'تم قبول التظلم', 'Appeal rejected': 'تم رفض التظلم',

  // ------------------------------------------------------------ gate decision reasons
  'Unrecognized': 'لوحة غير معروفة', 'Already inside': 'المركبة موجودة بالداخل بالفعل',
  'Permit suspended': 'التصريح موقوف', 'Permit expired': 'التصريح منتهي', 'No active permit': 'لا يوجد تصريح ساري',
  'Permit not allowed in this zone': 'التصريح غير مسموح به في هذه المنطقة', 'Zone full': 'المنطقة ممتلئة',
  'Barrier not responding': 'الحاجز لا يستجيب', 'Not recorded inside': 'المركبة غير مسجلة بالداخل',
  'Invalid qr code': 'رمز QR غير صحيح', 'Pass already used': 'التصريح مستخدم من قبل', 'Pass expired': 'التصريح منتهي',
  'Pass cancelled': 'التصريح ملغى', 'Outside the allowed time window': 'خارج الوقت المسموح', 'Exit': 'خروج',

  // ------------------------------------------------------------ seed data names
  'Zone A (Students)': 'المنطقة أ (الطلاب)', 'Zone B (Faculty/Staff)': 'المنطقة ب (هيئة التدريس والموظفون)',
  'Visitor Zone': 'منطقة الزوار', 'Gate 1': 'البوابة 1', 'Gate 2': 'البوابة 2', 'Visitor Gate': 'بوابة الزوار',

  // ------------------------------------------------------------ landing page
  'Campus parking that': 'موقف جامعي', 'opens the gate': 'يفتح البوابة', 'for the right car.': 'للسيارة الصحيحة.',
  'Campus parking that opens the gate for the right car.': 'موقف جامعي يفتح البوابة للسيارة الصحيحة.',
  'Permit management for campus parking': 'إدارة تصاريح مواقف الحرم الجامعي',
  'One system for digital permits, plate-recognition gates, visitor passes, violations, fines and live occupancy. Built for students, staff, security and administrators.':
    'نظام واحد للتصاريح الرقمية، وبوابات قراءة اللوحات، وتصاريح الزوار، والمخالفات والغرامات، ومتابعة الإشغال لحظة بلحظة. مصمم للطلاب والموظفين والأمن والإدارة.',
  'Sign in to your account': 'ادخل إلى حسابك', 'Try the gate simulator': 'جرّب محاكي البوابة',
  'gate decision target': 'الزمن المستهدف لقرار البوابة', 'configured on this campus': 'مُعدّة في هذا الحرم',
  '5 roles': '5 أدوار', 'each with its own workspace': 'لكل دور مساحة عمل خاصة',
  'How a gate decision is made': 'كيف تتخذ البوابة قرارها',
  'Plate is read': 'قراءة اللوحة', 'The camera at the gate recognises the licence plate.': 'كاميرا البوابة تتعرف على لوحة السيارة.',
  'Permit is checked': 'فحص التصريح', 'Active, not expired, not suspended, valid for this zone.': 'ساري، غير منتهي، غير موقوف، وصالح لهذه المنطقة.',
  'Capacity is checked': 'فحص السعة', 'The zone must have at least one free space.': 'يجب أن يوجد مكان واحد متاح على الأقل في المنطقة.',
  'Barrier opens': 'فتح الحاجز', 'Occupancy is updated and the decision is logged.': 'يتم تحديث الإشغال وتسجيل القرار.',
  'Unknown plates, expired or suspended permits and full zones are denied and logged.':
    'اللوحات غير المعروفة والتصاريح المنتهية أو الموقوفة والمناطق الممتلئة تُرفض ويُسجَّل الرفض.',
  'Everything parking needs, in one place': 'كل ما يحتاجه الموقف في مكان واحد',
  'Each feature maps to a functional requirement of the project specification.': 'كل ميزة تقابل متطلبًا وظيفيًا في مواصفات المشروع.',
  'Digital permits': 'تصاريح رقمية',
  'Register up to two vehicles and request a zone permit online. No paper stickers: the permit is linked to the plate.':
    'سجّل حتى مركبتين واطلب تصريح منطقة عبر الإنترنت. بدون ملصقات ورقية: التصريح مرتبط باللوحة.',
  'Plate-recognition gates': 'بوابات قراءة اللوحات',
  'The gate reads the plate, checks the permit, the zone type and the free spaces, then opens the barrier.':
    'البوابة تقرأ اللوحة وتفحص التصريح ونوع المنطقة والأماكن المتاحة ثم تفتح الحاجز.',
  'Visitor QR passes': 'تصاريح زوار برمز QR',
  'Hosts create single-use, time-bound passes for guests. A pass opens the visitor gate exactly once.':
    'المستضيف ينشئ تصريحًا لمرة واحدة ولمدة محددة لضيفه. التصريح يفتح بوابة الزوار مرة واحدة فقط.',
  'Violations and fines': 'المخالفات والغرامات',
  'Officers log violations with photo evidence. Fines follow the tariff and grow for repeat offenders.':
    'ضباط الأمن يسجلون المخالفات مع صورة كدليل. الغرامات حسب التعريفة وتزيد عند تكرار المخالفة.',
  'Online payment and appeals': 'الدفع والتظلم عبر الإنترنت',
  'Members pay fines online or appeal within seven days. Overdue fines suspend permits automatically.':
    'الأعضاء يدفعون الغرامات عبر الإنترنت أو يتظلمون خلال سبعة أيام. الغرامات المتأخرة توقف التصاريح تلقائيًا.',
  'Live dashboard': 'لوحة متابعة مباشرة',
  'Parking admins watch occupancy per zone, review requests and appeals, and run violation reports.':
    'مديرو المواقف يتابعون إشغال كل منطقة ويراجعون الطلبات والتظلمات ويستخرجون تقارير المخالفات.',
  'From registration to the open barrier': 'من التسجيل حتى فتح الحاجز',
  'Four steps take a member from a new account to driving through the gate.': 'أربع خطوات تنقل العضو من حساب جديد إلى المرور من البوابة.',
  'Register': 'سجّل', 'A student or staff member signs in and registers a vehicle by plate number.': 'الطالب أو الموظف يسجل الدخول ويسجل مركبته برقم اللوحة.',
  'Request': 'اطلب', 'They request a permit for a zone that accepts their permit type.': 'يطلب تصريحًا لمنطقة تقبل نوع تصريحه.',
  'Approve': 'موافقة', 'The parking admin reviews the request. Approved permits last until the semester ends.': 'مدير المواقف يراجع الطلب. التصريح المعتمد يستمر حتى نهاية الفصل الدراسي.',
  'Drive in': 'ادخل', 'At the gate the plate is recognised and the barrier opens when there is free space.': 'عند البوابة تُقرأ اللوحة ويُفتح الحاجز إذا وُجد مكان متاح.',
  'A workspace for every role': 'مساحة عمل لكل دور',
  'Access is role-based: each account only sees the actions its role allows.': 'الصلاحيات حسب الدور: كل حساب يرى فقط ما يسمح به دوره.',
  'Students and staff': 'الطلاب والموظفون', 'Vehicles, permits, fines, appeals, visitor passes and live availability.': 'المركبات والتصاريح والغرامات والتظلمات وتصاريح الزوار والأماكن المتاحة.',
  'Security officers': 'ضباط الأمن', 'Log violations with photo evidence and check zone availability.': 'تسجيل المخالفات مع صورة ومتابعة الأماكن المتاحة.',
  'Parking admins': 'مديرو المواقف', 'Approve permits, decide appeals, manage zone capacity and read reports.': 'اعتماد التصاريح والبت في التظلمات وإدارة سعة المناطق وقراءة التقارير.',
  'IT admins': 'مديرو تقنية المعلومات', 'Open a gate manually when hardware fails and purge old access logs.': 'فتح البوابة يدويًا عند تعطل الأجهزة وحذف سجلات الدخول القديمة.',
  'Business rules': 'قواعد العمل', 'Clear rules, enforced by the system': 'قواعد واضحة يطبقها النظام',
  'These limits are read live from the running system.': 'هذه الحدود تُقرأ مباشرة من النظام أثناء تشغيله.',
  'vehicles per member': 'مركبات لكل عضو', 'longest visitor pass': 'أطول مدة لتصريح زائر', 'active passes per host': 'تصاريح سارية لكل مستضيف',
  'to pay a fine': 'مهلة دفع الغرامة', 'to appeal a fine': 'مهلة التظلم من الغرامة', 'overdue fines suspend permits': 'غرامات متأخرة توقف التصاريح',
  'access-log retention': 'مدة حفظ سجل الدخول',
  'Ready to park?': 'جاهز لركن سيارتك؟',
  'Sign in with a demo account, or watch the gate make decisions in the simulator.': 'سجّل الدخول بحساب تجريبي أو شاهد البوابة تتخذ قراراتها في المحاكي.',
  'Open gate simulator': 'افتح محاكي البوابة',
  'Software Engineering course project · Cairo University (FCAI) · Team T6 · Prototype: payments, cameras and barriers are simulated.':
    'مشروع مقرر هندسة البرمجيات · جامعة القاهرة (كلية الحاسبات والذكاء الاصطناعي) · فريق T6 · نموذج أولي: الدفع والكاميرات والحواجز تعمل بالمحاكاة.',

  // ------------------------------------------------------------ sign in
  'Your campus parking, in one account.': 'موقفك الجامعي في حساب واحد.',
  'Manage vehicles and permits, pay or appeal fines, invite visitors and see free spaces before you leave home.':
    'أدِر مركباتك وتصاريحك، ادفع الغرامات أو تظلّم منها، ادعُ زوارك واعرف الأماكن المتاحة قبل خروجك من البيت.',
  'Five wrong passwords lock an account for 15 minutes.': 'خمس محاولات خاطئة لكلمة المرور تقفل الحساب 15 دقيقة.',
  'Use your university account to continue.': 'استخدم حسابك الجامعي للمتابعة.',
  'Your password': 'كلمة المرور', 'Demo accounts (click to sign in)': 'حسابات تجريبية (اضغط للدخول)',

  // ------------------------------------------------------------ member views
  'Your vehicles, permits and fines at a glance.': 'مركباتك وتصاريحك وغراماتك في نظرة واحدة.',
  'Your permit is suspended because of overdue fines. Pay them to get it reinstated.': 'تصريحك موقوف بسبب غرامات متأخرة. ادفعها ليعود التصريح.',
  'Active permits': 'التصاريح السارية', 'No request pending': 'لا توجد طلبات قيد المراجعة', 'Outstanding fines': 'الغرامات المستحقة',
  'Nothing overdue': 'لا توجد غرامات متأخرة', 'Active visitor passes': 'تصاريح الزوار السارية',
  'Parking availability': 'الأماكن المتاحة', 'Live free spaces per zone': 'الأماكن المتاحة الآن في كل منطقة',
  'Latest notifications': 'أحدث الإشعارات',
  'Full': 'ممتلئة', 'Almost full': 'شبه ممتلئة', 'Spaces available': 'توجد أماكن', 'No zones': 'لا توجد مناطق',
  'No parking zones are configured.': 'لا توجد مناطق مواقف مُعدّة.', 'No notifications': 'لا توجد إشعارات',
  'Messages about permits, fines and gates appear here.': 'رسائل التصاريح والغرامات والبوابات تظهر هنا.',
  'This vehicle is not on campus right now.': 'هذه المركبة ليست داخل الحرم الآن.',
  'Register vehicle': 'سجّل المركبة',
  'Remove': 'حذف', 'Remove vehicle': 'حذف المركبة',   'Sold a car? Remove it from the list to register another one.': 'بعت سيارة؟ احذفها من القائمة لتسجيل سيارة أخرى.',
  'Use this when you sold or no longer use this car. Its permit is revoked and the plate will no longer open a gate. Fines already issued stay on your account.':
    'استخدم هذا إذا بعت السيارة أو لم تعد تستخدمها. سيُلغى تصريحها ولن تفتح لوحتها أي بوابة. الغرامات التي صدرت بالفعل تبقى على حسابك.',
  'Drive the car out before removing it.': 'أخرج السيارة من الحرم قبل حذفها.',
  'This vehicle is parked on campus. Drive it out before removing it.': 'هذه المركبة داخل الحرم الآن. أخرجها أولًا ثم احذفها.', 'Plate number': 'رقم اللوحة', '3 to 10 letters or digits.': 'من 3 إلى 10 حروف أو أرقام.',
  'Make': 'الماركة', 'Model': 'الموديل', 'Colour': 'اللون', 'White': 'أبيض',
  'My vehicles': 'مركباتي', 'Find my car': 'أين سيارتي؟', 'No vehicles yet': 'لا توجد مركبات بعد',
  'Register your first vehicle to request a permit.': 'سجّل أول مركبة لك لتطلب تصريحًا.', 'Register a vehicle': 'تسجيل مركبة',
  'Send request': 'إرسال الطلب', 'Zones marked "not eligible" do not accept your permit type.': 'المناطق المكتوب بجانبها «غير مؤهل» لا تقبل نوع تصريحك.',
  'Permit request sent for review.': 'تم إرسال طلب التصريح للمراجعة.',
  'Register a vehicle first, then request a permit for it.': 'سجّل مركبة أولًا ثم اطلب لها تصريحًا.', 'Go to vehicles': 'اذهب إلى المركبات',
  'A permit links one vehicle to one zone until the end of the semester.': 'التصريح يربط مركبة واحدة بمنطقة واحدة حتى نهاية الفصل الدراسي.',
  'My permits': 'تصاريحي', 'No permits yet': 'لا توجد تصاريح بعد', 'Your permit requests will appear here.': 'طلبات تصاريحك ستظهر هنا.',
  'Request a permit': 'طلب تصريح',
  'Pay fine': 'دفع الغرامة', 'Appeal fine': 'التظلم من الغرامة', 'Submit appeal': 'تقديم التظلم', 'What happened?': 'ماذا حدث؟',
  'Evidence (optional)': 'الدليل (اختياري)', 'Document or photo reference': 'اسم مستند أو صورة', 'Appeal submitted.': 'تم تقديم التظلم.',
  'Outstanding': 'المستحق', 'Unpaid and overdue fines': 'الغرامات غير المدفوعة والمتأخرة', 'Overdue fines': 'الغرامات المتأخرة',
  'Total fines': 'إجمالي الغرامات', 'Since you joined': 'منذ انضمامك', 'My fines': 'غراماتي', 'Pay': 'ادفع', 'Appeal': 'تظلّم',
  'No fines': 'لا توجد غرامات', 'You have a clean record.': 'سجلك نظيف.',
  'Token copied.': 'تم نسخ الرمز.', 'Copy failed. Select the token and copy it manually.': 'تعذر النسخ. حدّد الرمز وانسخه يدويًا.',
  'Copy token': 'نسخ الرمز', 'Scan at gate': 'امسحه عند البوابة',
  'Create pass': 'إنشاء تصريح', 'Visitor name': 'اسم الزائر', 'Guest Speaker': 'اسم الضيف', 'Phone or e-mail': 'الهاتف أو البريد الإلكتروني',
  'Valid for (hours)': 'مدة الصلاحية (بالساعات)', 'Visitor plate (optional)': 'لوحة الزائر (اختياري)',
  'Enter how many hours the pass is valid for.': 'أدخل عدد ساعات صلاحية التصريح.', 'Visitor pass created.': 'تم إنشاء تصريح الزائر.',
  'Visitor pass created': 'تم إنشاء تصريح الزائر', 'Visitor pass': 'تصريح زائر', 'My passes': 'تصاريحي للزوار', 'Show': 'عرض',
  'No visitor passes': 'لا توجد تصاريح زوار', 'Create a pass and share the token with your guest.': 'أنشئ تصريحًا وشارك الرمز مع ضيفك.',
  'New visitor pass': 'تصريح زائر جديد',
  'Free spaces update whenever a vehicle passes a gate.': 'الأماكن المتاحة تتحدث كلما مرت مركبة من بوابة.',
  'Free spaces': 'الأماكن المتاحة', 'Entry and exit points': 'نقاط الدخول والخروج', 'Zone details': 'تفاصيل المناطق',
  'In-app messages about your permits, fines, appeals and gates.': 'رسائل داخل التطبيق عن تصاريحك وغراماتك وتظلماتك والبوابات.',
  'All notifications': 'كل الإشعارات',

  // ------------------------------------------------------------ security officer
  'Violation type': 'نوع المخالفة', 'Photo evidence': 'صورة الدليل',
  'A photo is mandatory. Prototype: only the file name is stored, the image is not uploaded.': 'الصورة إلزامية. في النموذج الأولي يُحفظ اسم الملف فقط ولا تُرفع الصورة.',
  'Violation recorded.': 'تم تسجيل المخالفة.', 'Last violation logged': 'آخر مخالفة مسجلة',
  'This plate is not registered. No fine was issued: the case was sent to the Parking Admin.': 'هذه اللوحة غير مسجلة. لم تصدر غرامة: تم إرسال الحالة إلى مدير المواقف.',
  'Record a parking violation. Repeat violations in the same semester cost 1.5x, then 2x.': 'سجّل مخالفة وقوف. تكرار المخالفة في نفس الفصل يضاعف الغرامة 1.5 مرة ثم مرتين.',
  'New violation': 'مخالفة جديدة', 'Fine tariff': 'تعريفة الغرامات', 'Base fine': 'الغرامة الأساسية', 'No tariff': 'لا توجد تعريفة',
  'Violations you have logged.': 'المخالفات التي سجلتها.', 'Logged violations': 'المخالفات المسجلة',
  'Nothing logged yet': 'لم تُسجَّل مخالفات بعد', 'Violations you record will be listed here.': 'المخالفات التي تسجلها ستظهر هنا.',

  // ------------------------------------------------------------ parking admin
  "Live occupancy and today's activity.": 'الإشغال الآن ونشاط اليوم.',
  'Pending permit requests': 'طلبات تصاريح قيد المراجعة', 'Awaiting your review': 'في انتظار مراجعتك',
  'Pending appeals': 'تظلمات قيد المراجعة', 'Awaiting your decision': 'في انتظار قرارك',
  'Violations today': 'مخالفات اليوم', 'Logged by security officers': 'سجّلها ضباط الأمن', 'Fines issued today': 'غرامات صدرت اليوم',
  'Recent gate activity': 'آخر نشاط للبوابات', 'No gate activity yet': 'لا يوجد نشاط للبوابات بعد',
  'Gate decisions appear here as vehicles arrive.': 'قرارات البوابات تظهر هنا عند وصول المركبات.', 'Latest 12 decisions': 'آخر 12 قرارًا',
  'Zone occupancy': 'إشغال المناطق',
  'Reject permit request': 'رفض طلب التصريح', 'Reject request': 'رفض الطلب', 'Why is this request rejected?': 'لماذا يُرفض هذا الطلب؟',
  'Request rejected.': 'تم رفض الطلب.', 'Reject': 'رفض', 'Accept': 'قبول',
  'No pending requests': 'لا توجد طلبات قيد المراجعة', 'New permit requests will show up here.': 'طلبات التصاريح الجديدة ستظهر هنا.',
  'Approve or reject requests. Approved permits are valid until the end of the semester.': 'وافق على الطلبات أو ارفضها. التصريح المعتمد صالح حتى نهاية الفصل الدراسي.',
  'Awaiting review': 'في انتظار المراجعة',
  'Accept appeal': 'قبول التظلم', 'Reject appeal': 'رفض التظلم', 'Accept and waive fine': 'قبول وإعفاء من الغرامة',
  'Decision note (optional)': 'ملاحظة على القرار (اختياري)', 'Note for the record': 'ملاحظة للسجل',
  'Appeal accepted. Fine waived.': 'تم قبول التظلم والإعفاء من الغرامة.', 'Appeal rejected.': 'تم رفض التظلم.',
  'No pending appeals': 'لا توجد تظلمات قيد المراجعة', 'Appeals submitted by members will show up here.': 'تظلمات الأعضاء ستظهر هنا.',
  'Accepting an appeal waives the fine. Rejecting it returns the fine with a 3-day extension.': 'قبول التظلم يُعفي من الغرامة. رفضه يعيد الغرامة مع مهلة 3 أيام إضافية.',
  'Awaiting decision': 'في انتظار القرار',
  'Capacity must be a whole number.': 'السعة يجب أن تكون رقمًا صحيحًا.',
  'Change the capacity of a zone. It cannot go below the current occupancy.': 'غيّر سعة المنطقة. لا يمكن أن تقل عن الإشغال الحالي.',
  'Violations': 'المخالفات', 'Fines issued': 'الغرامات الصادرة', 'Total amount': 'إجمالي المبلغ', 'Fines paid': 'الغرامات المدفوعة',
  'Collected so far': 'المحصّل حتى الآن', 'By violation type': 'حسب نوع المخالفة', 'No violations': 'لا توجد مخالفات',
  'Nothing was logged in this period.': 'لم يُسجَّل شيء في هذه الفترة.', 'Violations in period': 'مخالفات الفترة',
  'Violations and fines for a date range, plus every manual gate override.': 'المخالفات والغرامات في فترة محددة، مع كل عمليات الفتح اليدوي للبوابات.',
  'Violation report': 'تقرير المخالفات', 'Run report': 'استخراج التقرير', 'Manual gate overrides': 'عمليات الفتح اليدوي للبوابات',
  'No overrides': 'لا توجد عمليات فتح يدوي', 'Manual gate openings by IT admins are listed here.': 'عمليات الفتح اليدوي التي يقوم بها مديرو تقنية المعلومات تظهر هنا.',

  // ------------------------------------------------------------ IT admin
  'Open gate': 'افتح البوابة',
  'The barrier opens once. The override is logged with your name and the Parking Admin is notified.': 'الحاجز يُفتح مرة واحدة. تُسجَّل العملية باسمك ويُخطَر مدير المواقف.',
  'e.g. camera failure': 'مثال: عطل في الكاميرا',
  'Open a gate manually when the camera or the automatic decision fails.': 'افتح البوابة يدويًا عند تعطل الكاميرا أو القرار الآلي.',
  'No gates': 'لا توجد بوابات', 'No gates are configured.': 'لا توجد بوابات مُعدّة.', 'My overrides': 'عمليات الفتح اليدوي التي قمت بها',
  'No overrides yet': 'لا توجد عمليات فتح يدوي بعد', 'Gates you open manually are listed here.': 'البوابات التي تفتحها يدويًا تظهر هنا.',
  'Purge old access logs': 'حذف سجلات الدخول القديمة', 'Purge logs': 'حذف السجلات',
  'Housekeeping tasks for the system.': 'مهام صيانة النظام.', 'Access-log retention': 'مدة حفظ سجل الدخول',

  // ------------------------------------------------------------ gate simulator
  'Car arrives': 'سيارة تدخل', 'Car leaves': 'سيارة تخرج', 'Visitor scans QR': 'زائر يمسح رمز QR',
  'Plate read by the camera': 'اللوحة التي قرأتها الكاميرا', 'QR pass token': 'رمز تصريح QR', 'Paste the pass token': 'الصق رمز التصريح',
  'Barrier closed': 'الحاجز مغلق', 'Barrier open': 'الحاجز مفتوح', 'Waiting for a vehicle': 'في انتظار مركبة',
  'Choose a gate, enter a plate or token and send the event.': 'اختر بوابة، أدخل رقم لوحة أو رمزًا ثم أرسل الحدث.',
  'Access granted': 'مسموح بالدخول', 'Access denied': 'الدخول مرفوض', 'Where do I park?': 'أين أركن؟',
  'This session': 'هذه الجلسة', 'No events yet': 'لا توجد أحداث بعد',
  'Decisions made in this browser session are listed here.': 'القرارات التي تمت في هذه الجلسة تظهر هنا.',
  'Not stored: the server keeps the official access log': 'غير محفوظة: الخادم يحتفظ بسجل الدخول الرسمي',
  'Enter the QR token.': 'أدخل رمز QR.', 'Enter a plate number.': 'أدخل رقم اللوحة.',
  'Checking': 'جارٍ الفحص', 'Scanning the pass': 'جارٍ مسح التصريح', 'Reading the plate': 'جارٍ قراءة اللوحة',
  'Waiting for the decision...': 'في انتظار القرار...', 'No decision': 'لا يوجد قرار', 'The event could not be processed.': 'تعذرت معالجة الحدث.',
  'Send an event': 'إرسال حدث',
  'Stands in for the plate-recognition cameras, QR scanners and barriers. Every event is decided by the real system.':
    'يقوم مقام كاميرات قراءة اللوحات وماسحات QR والحواجز. كل حدث يقرره النظام الحقيقي.',
  'No gates are available. Check that the server is running, then reload the page.': 'لا توجد بوابات متاحة. تأكد أن الخادم يعمل ثم أعد تحميل الصفحة.',

  // ------------------------------------------------------------ parking guidance
  'your bay': 'مكانك', 'occupied': 'مشغول', 'free': 'متاح', 'Replay': 'إعادة العرض', 'Your bay': 'مكانك',
  'Enter through': 'ادخل من', 'the gate': 'البوابة', 'Drive to': 'اتجه إلى', 'Your bay is': 'مكانك هو', 'Entrance': 'المدخل',
  '.': '.',

  // ------------------------------------------------------------ messages from the server
  'Cannot reach the server. Check that it is still running.': 'تعذر الاتصال بالخادم. تأكد أنه ما زال يعمل.',
  'Please sign in again.': 'من فضلك سجّل الدخول مرة أخرى.', 'Wrong email or password.': 'البريد الإلكتروني أو كلمة المرور غير صحيحة.',
  'Access denied for your role.': 'هذا الإجراء غير مسموح لدورك.', 'Unknown API endpoint.': 'عنوان غير معروف.', 'Method not allowed.': 'طريقة الطلب غير مسموحة.',
  'Only IT Admins can override a gate (BR9).': 'مديرو تقنية المعلومات فقط يمكنهم فتح البوابة يدويًا (BR9).',
  'A reason is required for a manual override.': 'يجب كتابة سبب للفتح اليدوي.',
  'This fine belongs to another member.': 'هذه الغرامة تخص عضوًا آخر.', 'This vehicle belongs to another member.': 'هذه المركبة تخص عضوًا آخر.',
  'You have 3 or more overdue fines. Pay your fines first.': 'لديك 3 غرامات متأخرة أو أكثر. ادفع غراماتك أولًا.',
  'This vehicle already has a permit (or a pending request).': 'هذه المركبة لها تصريح بالفعل (أو طلب قيد المراجعة).',
  'A reason is required to reject a permit.': 'يجب كتابة سبب لرفض التصريح.',
  'University ID is not valid.': 'الرقم الجامعي غير صحيح.', 'Vehicle limit reached (maximum 2 vehicles).': 'وصلت للحد الأقصى للمركبات (مركبتان).',
  'This plate is already registered to a member.': 'هذه اللوحة مسجلة بالفعل لأحد الأعضاء.',
  'Invalid plate format (3-10 letters/digits).': 'صيغة اللوحة غير صحيحة (من 3 إلى 10 حروف أو أرقام).',
  'A photo is mandatory evidence; please attach one.': 'الصورة دليل إلزامي؛ من فضلك أرفق صورة.', 'Plate number is required.': 'رقم اللوحة مطلوب.',
  'Please give a reason for the appeal.': 'من فضلك اكتب سبب التظلم.', 'An appeal already exists for this violation.': 'يوجد تظلم بالفعل لهذه المخالفة.',
  'Appeal period ended (7 days from the violation).': 'انتهت مهلة التظلم (7 أيام من تاريخ المخالفة).', 'This appeal was already decided.': 'تم البت في هذا التظلم من قبل.',
  'Visitor name and phone/e-mail are required.': 'اسم الزائر والهاتف أو البريد الإلكتروني مطلوبان.',
  'The time window is invalid or already in the past.': 'الفترة الزمنية غير صحيحة أو انتهت بالفعل.',
  'A visitor pass can be valid for 24 hours at most.': 'تصريح الزائر يصلح 24 ساعة بحد أقصى.', 'You already have 3 active visitor passes.': 'لديك بالفعل 3 تصاريح زوار سارية.',
  'Capacity must be positive.': 'السعة يجب أن تكون أكبر من صفر.', 'Capacity cannot be lower than current occupancy.': 'السعة لا يمكن أن تقل عن الإشغال الحالي.',
  'Payment gateway is unreachable.': 'تعذر الوصول إلى بوابة الدفع.', 'Fine is under appeal; payment is blocked until the decision.': 'الغرامة قيد التظلم؛ الدفع موقوف حتى صدور القرار.',
  'Unknown violation type.': 'نوع مخالفة غير معروف.', 'The end date is before the start date.': 'تاريخ النهاية قبل تاريخ البداية.',
  'The request body must be a JSON object.': 'بيانات الطلب غير صحيحة.',
  'Your appeal was accepted. The fine is waived.': 'تم قبول تظلمك. تم الإعفاء من الغرامة.',
  'declined': 'مرفوض',
};

/** "WRONG_ZONE" -> "Wrong zone" -> Arabic, for enum values that arrive inside server sentences. */
const enumWord = (value, t) => {
  const text = String(value).replace(/_/g, ' ').toLowerCase();
  return t(text.charAt(0).toUpperCase() + text.slice(1));
};
const sideWord = (side) => (side === 'left' ? 'اليسار' : 'اليمين');

/* Texts that carry values. Each entry: [regex, (match, t) => Arabic]. t() translates a captured part. */
const PATTERNS = [
  // quantities
  [/^([\d,.]+) EGP$/, (m) => `${m[1]} جنيه`],
  [/^(\d+) days$/, (m) => `${m[1]} يوم`],
  [/^(\d+) h$/, (m) => `${m[1]} ساعة`],
  [/^(\d+) s$/, (m) => `${m[1]} ث`],
  [/^Under (\d+) s$/, (m) => `أقل من ${m[1]} ث`],
  [/^(\d+) gates$/, (m) => `${m[1]} بوابات`],
  [/^of (\d+) allowed$/, (m) => `من ${m[1]} مسموح بها`],
  [/^of (\d+) across campus$/, (m) => `من ${m[1]} في الحرم كله`],
  [/^free of (\d+)$/, (m) => `متاح من ${m[1]}`],
  [/^(\d+) occupied \(([\d.]+)%\)$/, (m) => `${m[1]} مشغول (${m[2]}%)`],
  [/^(\d+) of (\d+) registered$/, (m) => `${m[1]} من ${m[2]} مسجلة`],
  [/^(\d+) of (\d+) active$/, (m) => `${m[1]} من ${m[2]} سارية`],
  [/^(\d+) awaiting review$/, (m) => `${m[1]} في انتظار المراجعة`],
  [/^(\d+) overdue$/, (m) => `${m[1]} متأخرة`],
  [/^(\d+) full$/, (m) => `${m[1]} ممتلئة`],
  [/^(\d+) messages$/, (m) => `${m[1]} رسالة`],
  [/^(\d+) total$/, (m) => `الإجمالي ${m[1]}`],
  [/^(\d+) pending$/, (m) => `${m[1]} قيد المراجعة`],
  [/^(\d+) recorded$/, (m) => `${m[1]} مسجلة`],
  [/^(.+ EGP) already paid$/, (m, t) => `تم دفع ${t(m[1])}`],
  [/^(\u200f?\d+ \S+ \d{4}) to (\u200f?\d+ \S+ \d{4})$/, (m) => `من ${m[1]} إلى ${m[2]}`],
  [/^(\d+) overdue fines suspend your permits$/, (m) => `${m[1]} غرامات متأخرة توقف تصاريحك`],
  [/^(.+) \((\d+) EGP base\)$/, (m, t) => `${t(m[1])} (الأساس ${m[2]} جنيه)`],
  [/^(.+) \(not eligible\)$/, (m, t) => `${t(m[1])} (غير مؤهل)`],
  [/^(.+) occupancy$/, (m, t) => `إشغال ${t(m[1])}`],
  [/^by (.+)$/, (m) => `بواسطة ${m[1]}`],
  [/^until (.+)$/, (m) => `حتى ${m[1]}`],
  [/^Used (.+)$/, (m) => `استُخدم ${m[1]}`],
  [/^Reason: (.*)$/, (m) => `السبب: ${m[1]}`],
  [/^Evidence: (.*)$/, (m) => `الدليل: ${m[1]}`],
  [/^Bay (\S+)$/, (m) => `المكان ${m[1]}`],

  // member views
  [/^Welcome, (.+)$/, (m) => `مرحبًا، ${m[1]}`],
  [/^Vehicle (.+) registered\.$/, (m) => `تم تسجيل المركبة ${m[1]}.`],
  [/^Vehicle (.+) removed\.$/, (m) => `تم حذف المركبة ${m[1]}.`],
  [/^Remove (.+)$/, (m) => `حذف ${m[1]}`],
  [/^Vehicle (.+) was removed from your account\.( Its permit was revoked\.)?$/, (m) => `تم حذف المركبة ${m[1]} من حسابك.${m[2] ? ' تم إلغاء تصريحها.' : ''}`],
  [/^You can register up to (\d+) vehicles\. Each plate can belong to one member only\.$/, (m) => `يمكنك تسجيل حتى ${m[1]} مركبات. كل لوحة تخص عضوًا واحدًا فقط.`],
  [/^You have reached the limit of (\d+) vehicles\.$/, (m) => `وصلت للحد الأقصى وهو ${m[1]} مركبات.`],
  [/^Pay (.+ EGP) for "(.+)" with InstaPay\? The payment gateway is simulated in this prototype: no real money moves\.$/,
    (m, t) => `هل تدفع ${t(m[1])} عن مخالفة «${t(m[2])}» عن طريق إنستاباي؟ بوابة الدفع تعمل بالمحاكاة في هذا النموذج: لا تُحوَّل أموال حقيقية.`],
  [/^Pay (.+ EGP)$/, (m, t) => `ادفع ${t(m[1])}`],
  [/^Payment confirmed\. Receipt (.+)\.$/, (m) => `تم تأكيد الدفع. رقم الإيصال ${m[1]}.`],
  [/^Payment failed: (.+)\. The fine is still unpaid\.$/, (m, t) => `فشل الدفع: ${t(m[1])}. الغرامة ما زالت غير مدفوعة.`],
  [/^Explain why the (.+ EGP) fine should be waived\. Payment is blocked while the appeal is under review\.$/,
    (m, t) => `اشرح لماذا يجب الإعفاء من الغرامة (${t(m[1])}). الدفع موقوف أثناء مراجعة التظلم.`],
  [/^Fines are due within (\d+) days and can be appealed for (\d+) days\.$/, (m) => `الغرامات تُدفع خلال ${m[1]} يومًا ويمكن التظلم منها خلال ${m[2]} أيام.`],
  [/^Pass for (.+)$/, (m) => `تصريح باسم ${m[1]}`],
  [/^Valid (.+) to (.+)\. Single use\. The token was also sent to the visitor \(delivery is simulated in this prototype\)\.$/,
    (m) => `صالح من ${m[1]} إلى ${m[2]}. للاستخدام مرة واحدة. تم إرسال الرمز للزائر أيضًا (الإرسال بالمحاكاة في هذا النموذج).`],
  [/^Starts now\. Maximum (\d+) hours\.$/, (m) => `يبدأ الآن. الحد الأقصى ${m[1]} ساعة.`],
  [/^Single-use QR passes for your guests\. Up to (\d+) active passes, (\d+) hours each\.$/,
    (m) => `تصاريح QR لمرة واحدة لضيوفك. حتى ${m[1]} تصاريح سارية، ومدة كل تصريح حتى ${m[2]} ساعة.`],

  // officer + admin + IT views
  [/^A fine of (.+ EGP) was issued to the owner, due (.+)\.$/, (m, t) => `صدرت غرامة ${t(m[1])} على مالك المركبة، تُستحق في ${m[2]}.`],
  [/^Permit approved until (.+)\.$/, (m) => `تم اعتماد التصريح حتى ${m[1]}.`],
  [/^The member is notified with your reason\. Request for (.+), (.+)\.$/, (m, t) => `سيتم إخطار العضو بالسبب. الطلب خاص بالمركبة ${m[1]}، ${t(m[2])}.`],
  [/^The (.+ EGP) fine will be waived\.$/, (m, t) => `سيتم الإعفاء من الغرامة (${t(m[1])}).`],
  [/^The (.+ EGP) fine becomes payable again with 3 extra days\.$/, (m, t) => `الغرامة (${t(m[1])}) تعود مستحقة الدفع مع 3 أيام إضافية.`],
  [/^(.+) capacity set to (\d+)\.$/, (m, t) => `تم ضبط سعة ${t(m[1])} على ${m[2]}.`],
  [/^Capacity of (.+)$/, (m, t) => `سعة ${t(m[1])}`],
  [/^Open (.+) manually$/, (m, t) => `فتح ${t(m[1])} يدويًا`],
  [/^(.+) opened\.$/, (m, t) => `تم فتح ${t(m[1])}.`],
  [/^Gate access logs older than (\d+) days are deleted permanently\. This cannot be undone\.$/, (m) => `سجلات الدخول الأقدم من ${m[1]} يومًا تُحذف نهائيًا. لا يمكن التراجع عن ذلك.`],
  [/^(\d+) log entries removed\.$/, (m) => `تم حذف ${m[1]} سجل.`],
  [/^Nothing to purge: no log is older than (\d+) days\.$/, (m) => `لا يوجد ما يُحذف: لا توجد سجلات أقدم من ${m[1]} يومًا.`],
  [/^Gate access logs are kept for (\d+) days\. Purging removes every older entry\.$/, (m) => `سجلات الدخول تُحفظ ${m[1]} يومًا. الحذف يزيل كل ما هو أقدم.`],
  [/^Purge logs older than (\d+) days$/, (m) => `حذف السجلات الأقدم من ${m[1]} يومًا`],

  // gate + guidance
  [/^Guide me to my bay (\S+)$/, (m) => `أرشدني إلى مكاني ${m[1]}`],
  [/^Parking guidance$/, () => 'إرشادات الوقوف'],
  [/^No numbered bay is reserved for (.+)\. Park in any free bay in (.+)\.$/, (m, t) => `لا يوجد مكان مرقّم محجوز لـ ${t(m[1])}. اركن في أي مكان متاح في ${t(m[2])}.`],
  [/^Aisle (\d+) of (.+)\. Your bay (\S+) is number (\d+) on the (left|right)\.$/, (m, t) => `الممر ${m[1]} في ${t(m[2])}. مكانك ${m[3]} هو رقم ${m[4]} على ${sideWord(m[5])}.`],
  [/^(.+?)\s+\u2192\s+aisle (\d+)$/, (m, t) => `${t(m[1])}  \u2190  الممر ${m[2]}`],
  [/^Aisle (\d+)$/, (m) => `الممر ${m[1]}`],
  [/^aisle (\d+)$/, (m) => `الممر ${m[1]}`],
  [/^(left|right) side$/, (m) => `جهة ${sideWord(m[1])}`],
  [/^bay (\d+) of (\d+)$/, (m) => `المكان ${m[1]} من ${m[2]}`],
  [/^number (\d+) on the (left|right)$/, (m) => `رقم ${m[1]} على ${sideWord(m[2])}`],
  [/^, marked (\S+)\.$/, (m) => `، وعليه الرقم ${m[1]}.`],
  [/^(\S+): (your bay|occupied|free)$/, (m, t) => `${m[1]}: ${t(m[2])}`],

  // notifications written by the server
  [/^Gate (.+) opened manually by (.+?): (.*)$/, (m, t) => `تم فتح ${t(m[1])} يدويًا بواسطة ${m[2]}: ${m[3]}`],
  [/^New permit request (\S+) awaits review\.$/, (m) => `طلب تصريح جديد ${m[1]} في انتظار المراجعة.`],
  [/^Your permit was approved until (.+)\.$/, (m) => `تم اعتماد تصريحك حتى ${m[1]}.`],
  [/^Your permit was rejected: (.*)$/, (m) => `تم رفض تصريحك: ${m[1]}`],
  [/^Violation by unregistered vehicle (.+)\.$/, (m) => `مخالفة من مركبة غير مسجلة ${m[1]}.`],
  [/^Violation (\w+) recorded\. Fine: ([\d.]+) EGP, due (.+)\.$/, (m, t) => `تم تسجيل مخالفة «${enumWord(m[1], t)}». الغرامة: ${m[2]} جنيه، تُستحق في ${m[3]}.`],
  [/^Your appeal was rejected\. New due date: (.+)\.$/, (m) => `تم رفض تظلمك. تاريخ الاستحقاق الجديد: ${m[1]}.`],

  // errors written by the server
  [/^Account locked until (\d\d:\d\d)\. Try again later\.$/, (m) => `الحساب مقفل حتى ${m[1]}. حاول لاحقًا.`],
  [/^(.+) does not accept (\w+) permits\.$/, (m, t) => `${t(m[1])} لا تقبل تصاريح «${enumWord(m[2], t)}».`],
  [/^Fine is (\w+); nothing to pay\.$/, (m, t) => `حالة الغرامة «${enumWord(m[1], t)}»؛ لا يوجد ما يُدفع.`],
  [/^A (\w+) fine cannot be appealed\.$/, (m, t) => `لا يمكن التظلم من غرامة حالتها «${enumWord(m[1], t)}».`],
  [/^Pass is (\w+)\.$/, (m, t) => `حالة التصريح «${enumWord(m[1], t)}».`],
  [/^(.+) is full\.$/, (m, t) => `${t(m[1])} ممتلئة.`],
  [/^\w+ '(.+)' not found\.$/, (m) => `العنصر «${m[1]}» غير موجود.`],
  [/^'(\w+)' is too long \(max (\d+) characters\)\.$/, (m) => `الحقل «${m[1]}» طويل جدًا (الحد الأقصى ${m[2]} حرفًا).`],
  [/^'(\w+)' must be .+\.$/, (m) => `قيمة الحقل «${m[1]}» غير صحيحة.`],
  [/^Invalid input: (.*)$/, (m, t) => `بيانات غير صحيحة: ${t(m[1])}`],
  [/^Request failed \((\d+)\)\.$/, (m) => `فشل الطلب (${m[1]}).`],
];

const I18N = (() => {
  const KEY = 'scp.lang';
  let lang = 'en';
  try { if (localStorage.getItem(KEY) === 'ar') lang = 'ar'; } catch (_) { /* storage blocked: stay in English */ }
  const cache = new Map();

  function translate(core) {
    if (Object.prototype.hasOwnProperty.call(AR, core)) return AR[core];
    for (const [regex, build] of PATTERNS) {
      const match = regex.exec(core);
      if (match) return build(match, tr);
    }
    // "Plate · Reason" style texts: translate each part on its own
    if (core.includes(' \u00b7 ')) return core.split(' \u00b7 ').map(tr).join(' \u00b7 ');
    return core;
  }

  /** English -> current language. Surrounding spaces are kept; unknown text comes back unchanged. */
  function tr(text) {
    if (lang !== 'ar' || typeof text !== 'string' || !/[A-Za-z]/.test(text)) return text;
    if (cache.has(text)) return cache.get(text);
    const [, lead, core, trail] = /^(\s*)([\s\S]*?)(\s*)$/.exec(text);
    const out = lead + translate(core) + trail;
    if (cache.size < 4000) cache.set(text, out);
    return out;
  }

  function apply() {
    document.documentElement.lang = lang;
    document.documentElement.dir = lang === 'ar' ? 'rtl' : 'ltr';
  }

  function setLang(next) {
    lang = next === 'ar' ? 'ar' : 'en';
    try { localStorage.setItem(KEY, lang); } catch (_) { /* not saved: applies to this visit only */ }
    apply();
  }

  apply();
  return { tr, setLang, get lang() { return lang; } };
})();

const tr = I18N.tr;
