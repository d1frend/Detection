import cv2
import time
import base64
import numpy as np
import os
import sys
import requests
from ultralytics import YOLO

# --- НАСТРОЙКИ ---
BACKEND_URL = os.getenv("BACKEND_URL", "http://backend:8000") + "/api/events"
VIDEO_SOURCE = os.getenv("RTSP_URL", "video.mp4")  # Можно указать путь к файлу или RTSP

# Имена классов YOLOv11 (COCO dataset)
YOLO_CLASSES = {
    0: "person", 24: "backpack", 26: "handbag", 28: "suitcase"
}

PERSON_CLASS = 0
# Отслеживаем только: рюкзак, сумка, чемодан.
# Если нужно больше классов, добавь их ID сюда.
LEFT_OBJECT_CLASSES = {24, 26, 28}

MAX_COORD_DIST = 40
APPEAR_WINDOW = 12
MIN_INITIAL_IOU = 0.05
LEFT_SECONDS = 4  # Время (сек), через которое объект считается оставленным

OBJ_CONF_THR = 0.4
MIN_OBJ_AREA_FRAC = 0.0005
MAX_OBJ_AREA_FRAC = 0.2


# --- ВСПОМОГАТЕЛЬНЫЕ ФУНКЦИИ ---

def bbox_center(xyxy):
    x1, y1, x2, y2 = xyxy
    return (0.5 * (x1 + x2), 0.5 * (y1 + y2))


def iou(boxA, boxB):
    xA = max(boxA[0], boxB[0])
    yA = max(boxA[1], boxB[1])
    xB = min(boxA[2], boxB[2])
    yB = min(boxA[3], boxB[3])
    inter = max(0, xB - xA) * max(0, yB - yA)
    areaA = (boxA[2] - boxA[0]) * (boxA[3] - boxA[1])
    areaB = (boxB[2] - boxB[0]) * (boxB[3] - boxB[1])
    union = areaA + areaB - inter
    return inter / union if union > 0 else 0


def frame_to_base64(frame, quality=60):
    encode_param = [int(cv2.IMWRITE_JPEG_QUALITY), quality]
    _, buffer = cv2.imencode('.jpg', frame, encode_param)
    return base64.b64encode(buffer).decode('utf-8')


def send_event_to_backend(obj, frame):
    """Отправка события на сервер"""
    try:
        class_name = YOLO_CLASSES.get(obj.class_id, f"unknown_{obj.class_id}")

        # Рисуем рамку на кадре для отправки
        x1, y1, x2, y2 = map(int, obj.bbox)
        preview_frame = frame.copy()
        cv2.rectangle(preview_frame, (x1, y1), (x2, y2), (0, 0, 255), 3)

        payload = {
            "tracking_object_id": int(obj.tid) if isinstance(obj.tid, int) else 0,
            "class_name": class_name,
            "confidence": 1.0,  # Логическая уверенность
            "bbox": [float(x) for x in obj.bbox],
            "image_base64": frame_to_base64(preview_frame)
        }

        print(f"📡 Отправка события: {class_name} ID={obj.tid}")
        response = requests.post(BACKEND_URL, json=payload)

        if response.status_code == 200:
            print("✅ Событие успешно сохранено в БД")
        else:
            print(f"❌ Ошибка бэкенда: {response.status_code} {response.text}")

    except Exception as e:
        print(f"❌ Ошибка соединения с бэкендом: {e}")


# --- ЛОГИКА ТРЕКИНГА ---

class TrackedObject:
    def __init__(self, tid, bbox, class_id, frame_idx):
        self.tid = tid
        self.bbox = bbox
        self.class_id = class_id
        self.appeared_frame = frame_idx
        self.last_seen_frame = frame_idx
        self.owner_id = None
        self.last_owner_frame = None
        self.last_person_near_frame = None
        self.flagged_left = False  # Флаг, что мы уже отправили уведомление


def run(model_path="yolo11n.pt", target_fps=10):
    # Используем стандартную модель YOLO, которая скачается автоматически при первом запуске
    print(f"Загрузка модели {model_path}...")
    try:
        model = YOLO(model_path)
        print(f"✅ Модель {model_path} успешно загружена")
    except Exception as e:
        print(f"❌ Ошибка загрузки модели: {e}")
        print("Попытка загрузить модель yolov8n.pt...")
        model = YOLO("yolov8n.pt")
        print("✅ Модель yolov8n.pt успешно загружена")

    # Пытаемся открыть видеопоток
    print(f"Открытие источника видео: {VIDEO_SOURCE}")
    cap = cv2.VideoCapture(VIDEO_SOURCE)

    if not cap.isOpened():
        print("Ошибка: Не удалось открыть видео.")
        return

    orig_fps = cap.get(cv2.CAP_PROP_FPS)
    if orig_fps == 0 or np.isnan(orig_fps):
        orig_fps = 30  # Фолбэк

    ratio = orig_fps / target_fps if target_fps else 1
    frame_step = max(1, int(ratio))

    tracked_objects = {}
    frame_idx = 0

    track_classes = list(LEFT_OBJECT_CLASSES | {PERSON_CLASS})

    print("🚀 ML сервис запущен и обрабатывает видео...")

    while True:
        ret = cap.grab()
        if not ret:
            print("Конец видеопотока. Перезапуск...")
            cap.set(cv2.CAP_PROP_POS_FRAMES, 0)  # Зацикливание видео для демо
            continue

        if frame_idx % frame_step != 0:
            frame_idx += 1
            continue

        ret, frame = cap.retrieve()
        if not ret:
            break

        frame_h, frame_w = frame.shape[:2]
        frame_area = frame_h * frame_w
        current_time_sec = frame_idx / orig_fps

        # Трекинг
        results = model.track(
            frame,
            persist=True,
            tracker='botsort.yaml',
            verbose=False,
            conf=OBJ_CONF_THR,
            classes=track_classes
        )

        if not results:
            frame_idx += 1
            continue

        result = results[0]
        rboxes = getattr(result, 'boxes', None)

        if rboxes is None or getattr(rboxes, 'id', None) is None:
            frame_idx += 1
            continue

        xyxy_np = rboxes.xyxy.cpu().numpy().astype(float)
        cls_np = rboxes.cls.cpu().numpy().astype(int)
        ids_np = rboxes.id.cpu().numpy().astype(int)

        persons = []
        objects = []

        # Разбор детекций
        for i in range(len(xyxy_np)):
            class_id = cls_np[i]
            tid = ids_np[i]
            bbox = tuple(xyxy_np[i].tolist())

            box_area = (bbox[2] - bbox[0]) * (bbox[3] - bbox[1])
            area_frac = box_area / frame_area

            if class_id == PERSON_CLASS:
                persons.append({"tid": tid, "bbox": bbox})
            elif class_id in LEFT_OBJECT_CLASSES:
                if not (MIN_OBJ_AREA_FRAC <= area_frac <= MAX_OBJ_AREA_FRAC):
                    continue
                objects.append({"tid": tid, "bbox": bbox, "class": class_id})

        # Обновление трекера объектов
        now = frame_idx

        # Обновляем существующие или создаем новые
        for obj in objects:
            tid = obj["tid"]
            if tid in tracked_objects:
                tracked_objects[tid].bbox = obj["bbox"]
                tracked_objects[tid].last_seen_frame = now
            else:
                tracked_objects[tid] = TrackedObject(tid, obj["bbox"], obj["class"], now)

        # Логика владения (кто рядом с сумкой?)
        for tid, obj in tracked_objects.items():
            if obj.flagged_left: continue

            best_iou = 0.0
            best_person_id = None

            for p in persons:
                curr_iou = iou(p["bbox"], obj.bbox)
                if curr_iou > best_iou:
                    best_iou = curr_iou
                    best_person_id = p["tid"]

            # Привязка владельца
            if obj.owner_id is None:
                # Если высокий IoU при появлении — это владелец
                if best_iou > MIN_INITIAL_IOU:
                    if abs(obj.appeared_frame - now) <= APPEAR_WINDOW:
                        obj.owner_id = best_person_id
                        obj.last_owner_frame = now

                # Если рядом был человек недавно
                elif obj.last_person_near_frame is not None:
                    if now - obj.last_person_near_frame <= APPEAR_WINDOW:
                        obj.owner_id = "unknown_person"
                        obj.last_owner_frame = now
            else:
                # Если владелец или кто-то еще рядом, обновляем таймер
                if best_iou > 0.05:
                    obj.last_owner_frame = now

            # Проверка дистанции до людей (обновляем last_person_near_frame)
            for p in persons:
                if iou(p["bbox"], obj.bbox) > 0.05:
                    obj.last_person_near_frame = now

        # Проверка правила "Оставленный объект"
        threshold_frames = int(LEFT_SECONDS * orig_fps / frame_step) * frame_step  # Приблизительно

        # Очистка старых объектов
        to_delete = []

        for tid, obj in tracked_objects.items():
            if obj.flagged_left:
                continue

            # Если владельца еще не нашли — ждем
            if obj.owner_id is None:
                continue

            # Сколько кадров прошло с момента, как владелец был рядом
            frames_alone = now - obj.last_owner_frame if obj.last_owner_frame else 0

            # Конвертируем в секунды (примерно)
            seconds_alone = frames_alone / orig_fps

            if seconds_alone > LEFT_SECONDS:
                obj.flagged_left = True
                # !!! ОТПРАВКА НА БЭКЕНД !!!
                send_event_to_backend(obj, frame)

            # Удаление потерянных треков (если объект исчез с экрана надолго)
            if (now - obj.last_seen_frame) > (10 * orig_fps):
                to_delete.append(tid)

        for tid in to_delete:
            del tracked_objects[tid]

        frame_idx += 1


if __name__ == "__main__":
    # Пауза перед стартом, чтобы БД и Бэкенд успели подняться
    time.sleep(5)
    try:
        run()
    except Exception as e:
        print(f"CRITICAL ERROR: {e}")