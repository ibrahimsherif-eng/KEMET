import type { ProviderInfo } from './api';

export function providerLabel(reply: ProviderInfo, ar: boolean): string {
  const scope = reply.answer_scope;
  if (scope === 'generated') return ar ? 'Gemini · إجابة مولّدة بالذكاء الاصطناعي' : 'Gemini · AI-generated';
  const local = scope === 'catalog' ? (ar ? 'اسم الفهرس' : 'Catalog label')
    : scope === 'subject' ? (ar ? 'خلفية موثقة عن الاسم' : 'Sourced background')
    : ar ? 'السجل المحلي' : 'Local record';
  const status = reply.provider_status;
  if (status === 'command') return ar ? 'أمر محلي' : 'Local command';
  if (status === 'local_only') return local;
  if (status === 'requested' || status === 'cached' || status === 'shared') {
    const source = status === 'cached' ? (ar ? 'نتيجة Gemini محفوظة' : 'Gemini (cached)')
      : status === 'shared' ? (ar ? 'طلب Gemini مشترك' : 'Gemini (shared request)') : 'Gemini';
    if (scope || (reply.provider === 'local' && !reply.fallback_reason)) {
      return reply.provider === 'gemini' ? source + ' · ' + local : local;
    }
    return reply.fallback_reason === 'no_match'
      ? source + (ar ? ' لم يجد تطابقًا · ' : ' found no match · ') + local
      : source + (ar ? ' · حقائق موثقة' : ' · Registered facts');
  }
  if (!status) return reply.provider === 'local' ? local : 'Gemini';
  const reasons: Record<string, [string, string]> = {
    missing_key: ['No Gemini key', 'مفتاح Gemini غير مضبوط'],
    access: ['Check Gemini key or model access', 'تحقق من مفتاح Gemini وصلاحية النموذج'],
    network: ['Cannot reach Gemini', 'تعذر الاتصال بـ Gemini'],
    configuration: ['Invalid Gemini model setting', 'إعداد نموذج Gemini غير صالح'],
    retrieval: ['Local context failed', 'تعذر تجهيز السياق المحلي'],
    timeout: ['Gemini timed out', 'انتهت مهلة Gemini'],
    http_502: ['Gemini gateway error (502)', 'خطأ في بوابة Gemini (502)'],
    http_503: ['Gemini temporarily unavailable (503)', 'Gemini غير متاح مؤقتًا (503)'],
    retry_wait: ['Waiting to retry Gemini', 'في انتظار موعد إعادة المحاولة مع Gemini'],
    http_504: ['Gemini gateway timed out (504)', 'انتهت مهلة بوابة Gemini (504)'],
    provider_error: ['Gemini request failed', 'فشل طلب Gemini'],
    request_rejected: ['Gemini rejected the request', 'رفض Gemini الطلب'],
    rate_limit: ['Gemini rate limit', 'تم بلوغ حد طلبات Gemini'],
    cooldown: ['Waiting for Gemini quota', 'في انتظار تجدد حصة Gemini'],
    invalid_selection: ['Unverified Gemini selection', 'اختيار Gemini غير موثق'],
    incomplete: ['Incomplete Gemini reply', 'رد Gemini غير مكتمل'],
    invalid_response: ['Invalid Gemini reply', 'رد Gemini غير صالح'],
  };
  const reason = reasons[status]?.[ar ? 1 : 0] ?? (ar ? 'تعذّر إكمال الطلب' : 'Request failed');
  const wait = reply.retry_after ? (ar ? ` · أعد المحاولة بعد ${reply.retry_after} ث`
    : ` · Retry in ${reply.retry_after}s`) : '';
  return `${local} · ${reason}${wait}`;
}
