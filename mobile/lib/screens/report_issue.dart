import 'dart:io';

import 'package:flutter/material.dart';
import 'package:image_picker/image_picker.dart';

import '../api.dart';

/// FR-29: بلاغ عطل بوصف وصورة
class ReportIssueScreen extends StatefulWidget {
  final int apartmentId;
  final String apartmentName;
  const ReportIssueScreen({super.key, required this.apartmentId, required this.apartmentName});

  @override
  State<ReportIssueScreen> createState() => _ReportIssueScreenState();
}

class _ReportIssueScreenState extends State<ReportIssueScreen> {
  final text = TextEditingController();
  File? photo;
  String? error;
  bool busy = false;

  Future<void> pick() async {
    final x = await ImagePicker().pickImage(source: ImageSource.camera, maxWidth: 1600, imageQuality: 80);
    if (x != null) setState(() => photo = File(x.path));
  }

  Future<void> send() async {
    if (text.text.trim().isEmpty) {
      setState(() => error = 'اكتب وصفاً قصيراً للعطل.');
      return;
    }
    setState(() {
      busy = true;
      error = null;
    });
    try {
      final fields = {'apartment': '${widget.apartmentId}', 'description': text.text.trim()};
      if (photo != null) {
        await Api.upload('/maintenance/', photo!, 'photo', fields);
      } else {
        await Api.post('/maintenance/', fields);
      }
      if (mounted) Navigator.pop(context, true);
    } catch (e) {
      setState(() => error = e.toString());
    } finally {
      if (mounted) setState(() => busy = false);
    }
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      appBar: AppBar(title: Text('عطل في ${widget.apartmentName}')),
      body: ListView(
        padding: const EdgeInsets.all(16),
        children: [
          if (error != null) Text(error!, style: TextStyle(color: Theme.of(context).colorScheme.error)),
          const SizedBox(height: 8),
          TextField(controller: text, maxLines: 4, decoration: const InputDecoration(labelText: 'ما المشكلة؟', hintText: 'مثال: المكيف في غرفة النوم لا يعمل')),
          const SizedBox(height: 16),
          if (photo != null) ClipRRect(borderRadius: BorderRadius.circular(12), child: Image.file(photo!, height: 200, fit: BoxFit.cover)),
          TextButton.icon(onPressed: pick, icon: const Icon(Icons.photo_camera_outlined), label: Text(photo == null ? 'أضف صورة (اختياري)' : 'التقط صورة أخرى')),
          const SizedBox(height: 16),
          FilledButton(onPressed: busy ? null : send, child: Text(busy ? 'جارٍ الإرسال...' : 'أرسل البلاغ')),
        ],
      ),
    );
  }
}
