// MongoDB shell script for NoSQL Booster — copy/paste and run
// Sets on every document: isAI=true, isExam=false, isFree=false, isNotification=false
// Note: mongo_insert.js from `python generate_mongo_script.py` already adds these on insert.
// Use this script to backfill or fix existing collections that lack the flags.
//
// Switch database first if needed:
//   db = db.getSiblingDB("pte");

var _flags = { isAI: true, isExam: false, isFree: false, isNotification: false };

db.getCollection("answer_short_question").updateMany({}, { $set: _flags });
db.getCollection("dictation").updateMany({}, { $set: _flags });
db.getCollection("repeat_sentence").updateMany({}, { $set: _flags });
db.getCollection("retell_lecture").updateMany({}, { $set: _flags });
db.getCollection("summarise_group_discussion").updateMany({}, { $set: _flags });
db.getCollection("respond_situation").updateMany({}, { $set: _flags });
db.getCollection("listeningsummary").updateMany({}, { $set: _flags });
db.getCollection("listening_mcq_single").updateMany({}, { $set: _flags });
db.getCollection("listening_mcq_multiple").updateMany({}, { $set: _flags });
db.getCollection("listeningFib").updateMany({}, { $set: _flags });
db.getCollection("selectmissingword").updateMany({}, { $set: _flags });
db.getCollection("highlightcorrectsummary").updateMany({}, { $set: _flags });
db.getCollection("listening_hiw").updateMany({}, { $set: _flags });
db.getCollection("describe_image").updateMany({}, { $set: _flags });
db.getCollection("reading_fib").updateMany({}, { $set: _flags });
db.getCollection("reading_mcq_single").updateMany({}, { $set: _flags });
db.getCollection("reading_mcq_multiple").updateMany({}, { $set: _flags });
db.getCollection("reading_reorder").updateMany({}, { $set: _flags });
db.getCollection("reading_drag_drop").updateMany({}, { $set: _flags });
db.getCollection("read_aloud").updateMany({}, { $set: _flags });
db.getCollection("writing_essay").updateMany({}, { $set: _flags });
db.getCollection("writing_summary").updateMany({}, { $set: _flags });

print("Updated all PTE collections with isAI, isExam, isFree, isNotification.");
