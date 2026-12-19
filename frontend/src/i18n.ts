import type { Artifact } from './api';
export type Language = 'ar' | 'en';
import labels from '../../knowledge/labels_ar.json';
const arabicArtifactNames: Record<string, string> = labels;
const messages = {
  ar: { collection: 'المجموعة', explore: 'استكشف المجموعة', guide: 'المرشد الصوتي', intro: 'اقترب من آثار مصر',
    subtitle: 'ابدأ بقطع لها سجلات موثقة، ثم استكشف فهرس بيانات التدريب كاملًا.',
    curated: 'قطع موثقة', researchCatalog: 'فهرس البحث',
    curatedNote: 'سجلات مرتبطة بالمتحف، مع حقائق تاريخية وروابط مصادر.',
    catalogNote: 'تضم القائمة كل فئات بيانات التدريب. السجلات غير الموثقة تنتظر مراجعة الهوية والمصادر.',
    showCatalog: 'عرض الفهرس كاملًا', showCurated: 'عرض القطع الموثقة',
    sourcedLabel: 'سجل موثق', datasetLabel: 'فئة بيانات',
    search: 'ابحث في الفهرس', searchButton: 'بحث', all: 'كل الفئات',
    sourced: 'بمعلومات موثّقة', sort: 'ترتيب', nameSort: 'الاسم', categorySort: 'الفئة',
    records: 'قطعة', recordSingular: 'قطعة', pending: 'تفاصيل هذه القطعة قيد التوثيق.', periodPending: 'العصر قيد التوثيق',
    choose: 'استكشف القطعة', image: 'صورة مرجعية من بيانات التدريب',
    empty: 'لا توجد قطع تطابق البحث أو الفلتر.', clearFilters: 'امسح الفلاتر', loading: 'جارٍ فتح المجموعة…',
    error: 'تعذّر تحميل المجموعة. أعد تحميل الصفحة.', retry: 'إعادة المحاولة',
    categories: { statue: 'تماثيل وشخصيات', mask: 'أقنعة', stela: 'لوحات حجرية', shrine: 'مقاصير', other: 'أخرى', sarcophagus: 'توابيت', papyrus: 'برديات', jewelry: 'حُلي', pottery: 'فخار', tool: 'أدوات', relief: 'نقوش بارزة', inscription: 'نصوص أثرية' },
    inscription: 'النقش الموثّق', periodLabel: 'العصر', catalogName: 'اسم الفئة في بيانات التدريب',
    home: 'الرئيسية', facts: 'معلومات موثّقة', unavailable: 'المعلومات التاريخية لم تُراجع بعد',
    guideModes: 'وضع المرشد', localRecords: 'السجلات المحلية', geminiFacts: 'Gemini · مرشد ذكي',
    neuralVoice: 'صوت طبيعي · عبر الإنترنت', offlineVoice: 'صوت محلي · بدون إنترنت', deviceVoice: 'صوت الجهاز',
    voiceResetNote: 'تغيير هذا الخيار يبدأ محادثة جديدة.',
    apiKey: {
      title: 'مفتاح مزوّد الذكاء الاصطناعي',
      provider: 'المزوّد الحالي: Gemini', configured: 'مُعدّ على هذا الجهاز',
      unconfigured: 'غير مُعدّ — الإجابات المحلية متاحة', add: 'أضف مفتاحًا أو استبدله',
      placeholder: 'ألصق مفتاح API', save: 'حفظ المفتاح', remove: 'حذف المفتاح',
      saved: 'تم حفظ المفتاح على هذا الجهاز.', removed: 'تم حذف المفتاح.',
      storage: 'يُحفظ في ملف .env المحلي ولا يُعرض في المتصفح بعد الحفظ.',
    },
  },
  en: { collection: 'Collection', explore: 'Explore the collection', guide: 'Voice guide', intro: 'Look closer at Egypt’s objects',
    subtitle: 'Begin with museum-linked records, then explore the complete research catalog.',
    curated: 'Verified objects', researchCatalog: 'Research catalog',
    curatedNote: 'Museum-linked records with historical facts and direct source links.',
    catalogNote: 'All training dataset labels. Unverified entries await identity and source review.',
    showCatalog: 'Browse the full catalog', showCurated: 'View verified objects',
    sourcedLabel: 'Sourced record', datasetLabel: 'Dataset label',
    search: 'Search the catalog', searchButton: 'Search', all: 'All categories',
    sourced: 'Sourced information', sort: 'Sort by', nameSort: 'Name', categorySort: 'Category',
    records: 'artifacts', recordSingular: 'artifact', pending: 'This artifact’s details await source verification.', periodPending: 'Period not verified',
    choose: 'Explore artifact', image: 'Dataset training reference image',
    empty: 'No artifacts match this search or filter.', clearFilters: 'Clear filters', loading: 'Opening the collection…',
    error: 'Could not load the collection. Reload the page.', retry: 'Reload',
    categories: { statue: 'Statues and figures', mask: 'Masks', stela: 'Stelae', shrine: 'Shrines', other: 'Other', sarcophagus: 'Sarcophagi', papyrus: 'Papyri', jewelry: 'Jewelry', pottery: 'Pottery', tool: 'Tools', relief: 'Reliefs', inscription: 'Inscriptions' },
    inscription: 'Verified inscription', periodLabel: 'Period', catalogName: 'Dataset catalog name',
    home: 'Home', facts: 'Sourced facts', unavailable: 'Historical details await review',
    guideModes: 'Guide modes', localRecords: 'Local records', geminiFacts: 'Gemini · AI guide',
    neuralVoice: 'Neural voice · online', offlineVoice: 'Local voice · offline', deviceVoice: 'Device voice',
    voiceResetNote: 'Changing this option starts a new conversation.',
    apiKey: {
      title: 'AI provider key',
      provider: 'Current provider: Gemini', configured: 'Configured on this laptop',
      unconfigured: 'Not configured — local answers still work', add: 'Add or replace key',
      placeholder: 'Paste API key', save: 'Save key', remove: 'Remove key',
      saved: 'Key saved on this laptop.', removed: 'Key removed.',
      storage: 'Saved in the local .env file. The key is never shown again after saving.',
    },
  },
} as const;
export function t(language: Language) { return messages[language]; }
export function artifactName(artifact: Artifact, language: Language) {
  return language === 'ar' ? artifact.name_ar || arabicArtifactNames[artifact.name] || artifact.name : artifact.name;
}
export function artifactDescription(artifact: Artifact, language: Language) {
  return language === 'ar' ? artifact.description_ar || artifact.description : artifact.description;
}
