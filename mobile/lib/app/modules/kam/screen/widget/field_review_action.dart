import 'package:flutter/material.dart';
import 'package:get/get.dart';
import '../../../../core/api/api_client.dart';
import '../../../../common/screen/widget/skeleton_loader.dart';
import '../../data/kam_repository.dart';
import 'field_review_editor.dart';

class FieldReviewAction extends StatefulWidget {
  final String reviewId;
  const FieldReviewAction({super.key,required this.reviewId});
  @override
  State<FieldReviewAction> createState() => _FieldReviewActionState();
}

class _FieldReviewActionState extends State<FieldReviewAction> {
  late final repo=Get.isRegistered<KamRepository>() ? Get.find<KamRepository>() :
    KamRepository(Get.isRegistered<ApiClient>() ? Get.find<ApiClient>() : ApiClient());
  KamRecord? review;
  KamRecord? selection;
  bool busy=false;
  bool done=false;
  String? error;

  Future<void> run(String action) async {
    setState(() { busy=true; error=null; });
    try {
      if (action=='validate') {
        await repo.validateReview(widget.reviewId,selection!);
        if (mounted) { setState(() => done=true); }
      } else {
        final result=action=='reload' ? await repo.rebaseReview(widget.reviewId,selection!) : await repo.fieldReview(widget.reviewId);
        if (mounted) { setState(() {
          review=result; done=result['state']!='pending';
          selection=action=='reload' ? {...selection!,'revision':result['revision'],'expected_version':result['base_version'],'proposed':result['changes']} : reviewSelection(result);
        }); }
      }
    } catch (_) {
      if (mounted) setState(() => error='La revue ne peut pas être enregistrée ou chargée. Vos corrections sont conservées ; actualisez le diff et réessayez.');
    } finally { if (mounted) { setState(() => busy=false); } }
  }

  @override
  Widget build(BuildContext context) => Column(crossAxisAlignment: CrossAxisAlignment.start,children: [
    if (error!=null) Text(error!),
    if (busy) const SkeletonBox(height: 96,width: double.infinity)
    else if (done) const Text('Revue enregistrée. Consultez le dossier de référence pour la décision courante.')
    else if (review!=null && selection!=null) ...[
      FieldReviewEditor(review: review!,selection: selection!,onChanged: (value) => setState(() => selection=value),onReload: () => run('reload')),
      FilledButton(onPressed: () => run('validate'),child: const Text('Valider les modifications conservées')),
    ] else TextButton(onPressed: () => run('load'),child: const Text('Relire les informations du dossier')),
  ]);
}
