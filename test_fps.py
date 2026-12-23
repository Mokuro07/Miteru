import ctypes
import os
import struct

k32 = ctypes.windll.kernel32
k32.OpenFileMappingW.restype = ctypes.c_void_p
k32.OpenFileMappingW.argtypes = [ctypes.c_uint, ctypes.c_bool, ctypes.c_wchar_p]
k32.MapViewOfFile.restype = ctypes.c_void_p
k32.MapViewOfFile.argtypes = [ctypes.c_void_p, ctypes.c_uint, ctypes.c_uint, ctypes.c_uint, ctypes.c_size_t]
k32.UnmapViewOfFile.argtypes = [ctypes.c_void_p]
k32.CloseHandle.argtypes = [ctypes.c_void_p]

def read_rtss_fps():
    hMap = k32.OpenFileMappingW(0x0004, False, 'RTSSSharedMemoryV2')
    if not hMap:
        return None
    try:
        ptr = k32.MapViewOfFile(hMap, 0x0004, 0, 0, 0)
        if not ptr:
            return None
        try:
            buf = ctypes.string_at(ptr, 64)
            sig = buf[:4]
            if sig != b'SSTR':
                return None
            ver, appEntrySize, appArrOffset, appArrSize = struct.unpack('<IIII', buf[4:20])
            lastPid, = struct.unpack('<I', ctypes.string_at(ptr + 48, 4))
            
            apps = []
            active_game = None
            for i in range(appArrSize):
                entry_ptr = ptr + appArrOffset + (i * appEntrySize)
                entry_buf = ctypes.string_at(entry_ptr, 320)
                pid, = struct.unpack('<I', entry_buf[0:4])
                if pid == 0:
                    continue
                raw_name = entry_buf[4:264].split(b'\x00')[0].decode('latin1', errors='replace')
                name = os.path.basename(raw_name)
                time0, time1, frames, frameTime = struct.unpack('<IIII', entry_buf[268:284])
                fps = (1000.0 * frames / (time1 - time0)) if (time1 > time0 and frames > 0) else 0.0
                fps_inst = (1000000.0 / frameTime) if frameTime > 0 else 0.0
                statFlags, statTime0, statTime1, statFrames, statCount, fMin, fAvg, fMax = struct.unpack('<IIIIIIII', entry_buf[284:316])
                
                app_info = {
                    'pid': pid,
                    'name': name,
                    'fps': round(fps, 1),
                    'fps_inst': round(fps_inst, 1),
                    'frametime_ms': round(frameTime / 1000.0, 2) if frameTime > 0 else None,
                    'fMin': fMin if fMin != 0xFFFFFFFF else None,
                    'fAvg': fAvg if fAvg > 0 else None,
                    'fMax': fMax if fMax > 0 else None,
                    'is_foreground': (pid == lastPid)
                }
                apps.append(app_info)
                if pid == lastPid and fps > 0:
                    active_game = app_info
                elif fps > 0 and (active_game is None or fps > active_game['fps']):
                    active_game = app_info

            return {'apps': apps, 'active': active_game, 'rtss_running': True}
        finally:
            k32.UnmapViewOfFile(ptr)
    finally:
        k32.CloseHandle(hMap)

def read_msi_afterburner_fps():
    hMap = k32.OpenFileMappingW(0x0004, False, 'MAHMSharedMemory')
    if not hMap:
        return None
    try:
        ptr = k32.MapViewOfFile(hMap, 0x0004, 0, 0, 0)
        if not ptr:
            return None
        try:
            buf = ctypes.string_at(ptr, 32)
            sig = buf[:4]
            if sig != b'MAHM':
                return None
            ver, headerSize, numEntries, entrySize = struct.unpack('<IIII', buf[4:20])
            fps = None
            frametime = None
            for i in range(numEntries):
                e_ptr = ptr + headerSize + (i * entrySize)
                e_buf = ctypes.string_at(e_ptr, entrySize)
                srcName = e_buf[0:260].split(b'\x00')[0].decode('latin1', errors='replace')
                # data float is at offset 260*4 + 4 = 1044? Let's check struct
                # struct: szSrcName[260], szSrcUnits[260], szLocalizedSrcName[260], szLocalizedSrcUnits[260], szRecommendedFormat[260] -> 260*5 = 1300
                # float data at 1300, float minLimit at 1304, float maxLimit at 1308, DWORD dwFlags at 1312, DWORD dwGpu at 1316, DWORD dwSrcId at 1320
                data, minLim, maxLim, dwFlags, dwGpu, dwSrcId = struct.unpack('<fffIII', e_buf[1300:1324])
                if dwSrcId == 0x00000050: # MONITORING_SOURCE_ID_FRAMERATE
                    fps = data
                elif dwSrcId == 0x00000051: # MONITORING_SOURCE_ID_FRAMETIME
                    frametime = data
            return {'fps': round(fps, 1) if fps is not None and fps < 10000 else None,
                    'frametime': round(frametime, 2) if frametime is not None else None}
        finally:
            k32.UnmapViewOfFile(ptr)
    finally:
        k32.CloseHandle(hMap)

if __name__ == '__main__':
    print('RTSS:', read_rtss_fps())
    print('MSIAB:', read_msi_afterburner_fps())
