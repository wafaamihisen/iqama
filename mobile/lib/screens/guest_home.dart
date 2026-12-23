import 'package:flutter/material.dart';

import '../api.dart';
import 'report_issue.dart';

const _statusAr = {
  'pending': 'بانتظار الدفع',
  'confirmed': 'مؤكد',
  'checked_in': 'أنت في الشقة',
  'completed': 'منتهٍ',
  'cancelled': 'ملغى',
};

class GuestHome extends StatefulWidget {
  final Future<void> Function() onLogout;
  const GuestHome({super.key, required this.onLogout});

  @override
  State<GuestHome> createState() => _GuestHomeState();
}

class _GuestHomeState extends State<GuestHome> {
  late Future<List<dynamic>> bookings = _load();

  Future<List<dynamic>> _load() async => results(await Api.get('/bookings/'));

  Future<void> _refresh() async {
    setState(() => bookings = _load());
    await bookings;
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      appBar: AppBar(
        title: const Text('حجوزاتي'),
        actions: [IconButton(onPressed: widget.onLogout, icon: const Icon(Icons.logout), tooltip: 'خروج')],
      ),
      body: FutureBuilder<List<dynamic>>(
        future: bookings,
        builder: (context, snap) {
          if (snap.connectionState != ConnectionState.done) return const Center(child: CircularProgressIndicator());
          if (snap.hasError) return Center(child: Text(snap.error.toString()));
          final list = snap.data!;
          if (list.isEmpty) {
            return const Center(child: Padding(
              padding: EdgeInsets.all(24),
              child: Text('لا حجوزات بعد. احجز من موقع إقامة وستظهر حجوزاتك هنا.', textAlign: TextAlign.center),
            ));
          }
          return RefreshIndicator(
            onRefresh: _refresh,
            child: ListView.separated(
              padding: const EdgeInsets.all(16),
              itemCount: list.length,
              separatorBuilder: (_, __) => const SizedBox(height: 12),
              itemBuilder: (context, i) => _BookingCard(b: list[i], onChanged: _refresh),
            ),
          );
        },
      ),
    );
  }
}

class _BookingCard extends StatelessWidget {
  final Map<String, dynamic> b;
  final VoidCallback onChanged;
  const _BookingCard({required this.b, required this.onChanged});

  bool get active => b['status'] == 'confirmed' || b['status'] == 'checked_in';

  @override
  Widget build(BuildContext context) {
    final theme = Theme.of(context);
    return Card(
      elevation: 0,
      shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(12), side: BorderSide(color: Colors.grey.shade300)),
      child: Padding(
        padding: const EdgeInsets.all(16),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            Row(children: [
              Expanded(child: Text(b['apartment_name'], style: theme.textTheme.titleMedium?.copyWith(fontWeight: FontWeight.w600))),
              Chip(label: Text(_statusAr[b['status']] ?? b['status']), visualDensity: VisualDensity.compact),
            ]),
            Text('${b['city']} · ${b['check_in']} – ${b['check_out']} · ${b['nights']} ليالٍ'),
            Text('المجموع \$${b['total_price']} · المدفوع \$${b['paid_amount']}', style: theme.textTheme.bodySmall),
            if (active) ...[
              const Divider(height: 24),
              Text('العنوان', style: theme.textTheme.labelMedium),
              Text(b['address'] ?? ''),
              const SizedBox(height: 8),
              Text('تعليمات الدخول', style: theme.textTheme.labelMedium),
              Text((b['access_instructions'] ?? '').toString().isEmpty ? 'سيتواصل معك فريقنا قبل الوصول.' : b['access_instructions']),
              const SizedBox(height: 12),
              OutlinedButton.icon(
                icon: const Icon(Icons.build_outlined),
                label: const Text('أبلغ عن عطل'),
                onPressed: () async {
                  final sent = await Navigator.push<bool>(context,
                      MaterialPageRoute(builder: (_) => ReportIssueScreen(apartmentId: b['apartment'], apartmentName: b['apartment_name'])));
                  if (sent == true && context.mounted) {
                    ScaffoldMessenger.of(context).showSnackBar(const SnackBar(content: Text('وصل بلاغك، وسيصلك فني الصيانة قريباً.')));
                  }
                },
              ),
            ],
          ],
        ),
      ),
    );
  }
}
