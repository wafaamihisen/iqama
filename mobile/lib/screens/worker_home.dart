import 'dart:io';

import 'package:flutter/material.dart';
import 'package:image_picker/image_picker.dart';

import '../api.dart';

/// FR-28: مهام اليوم للعامل، وإغلاق كل مهمة بصورة تثبت الإنجاز
class WorkerHome extends StatefulWidget {
  final Future<void> Function() onLogout;
  const WorkerHome({super.key, required this.onLogout});

  @override
  State<WorkerHome> createState() => _WorkerHomeState();
}

class _WorkerHomeState extends State<WorkerHome> {
  late Future<List<dynamic>> tasks = _load();

  Future<List<dynamic>> _load() async => results(await Api.get('/tasks/today/'));

  Future<void> _refresh() async {
    setState(() => tasks = _load());
    await tasks;
  }

  Future<void> complete(Map<String, dynamic> t) async {
    final x = await ImagePicker().pickImage(source: ImageSource.camera, maxWidth: 1600, imageQuality: 80);
    if (x == null) return;
    try {
      await Api.upload('/tasks/${t['id']}/complete/', File(x.path), 'photo');
      if (!mounted) return;
      ScaffoldMessenger.of(context).showSnackBar(const SnackBar(content: Text('أُغلقت المهمة. شكراً لك.')));
      _refresh();
    } catch (e) {
      if (!mounted) return;
      ScaffoldMessenger.of(context).showSnackBar(SnackBar(content: Text(e.toString())));
    }
  }

  @override
  Widget build(BuildContext context) {
    final today = DateTime.now().toIso8601String().substring(0, 10);
    return Scaffold(
      appBar: AppBar(
        title: const Text('مهام اليوم'),
        actions: [IconButton(onPressed: widget.onLogout, icon: const Icon(Icons.logout), tooltip: 'خروج')],
      ),
      body: FutureBuilder<List<dynamic>>(
        future: tasks,
        builder: (context, snap) {
          if (snap.connectionState != ConnectionState.done) return const Center(child: CircularProgressIndicator());
          if (snap.hasError) return Center(child: Text(snap.error.toString()));
          final list = snap.data!;
          return RefreshIndicator(
            onRefresh: _refresh,
            child: list.isEmpty
                ? ListView(children: const [SizedBox(height: 160), Center(child: Text('لا مهام اليوم. اسحب للتحديث.'))])
                : ListView.separated(
                    padding: const EdgeInsets.all(16),
                    itemCount: list.length,
                    separatorBuilder: (_, __) => const SizedBox(height: 12),
                    itemBuilder: (context, i) {
                      final t = list[i];
                      final overdue = (t['due_date'] as String).compareTo(today) < 0;
                      final repair = t['kind'] == 'repair';
                      return Card(
                        elevation: 0,
                        shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(12), side: BorderSide(color: Colors.grey.shade300)),
                        child: Padding(
                          padding: const EdgeInsets.all(16),
                          child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
                            Row(children: [
                              Icon(repair ? Icons.build_outlined : Icons.cleaning_services_outlined, color: Theme.of(context).colorScheme.primary),
                              const SizedBox(width: 8),
                              Expanded(child: Text(t['title'], style: const TextStyle(fontWeight: FontWeight.w600))),
                            ]),
                            const SizedBox(height: 6),
                            Text('${t['apartment_name']} · ${t['address']}'),
                            if (overdue) Text('متأخرة منذ ${t['due_date']}', style: TextStyle(color: Theme.of(context).colorScheme.error)),
                            const SizedBox(height: 12),
                            FilledButton.icon(onPressed: () => complete(t), icon: const Icon(Icons.photo_camera), label: const Text('صوّر وأغلق المهمة')),
                          ]),
                        ),
                      );
                    },
                  ),
          );
        },
      ),
    );
  }
}
