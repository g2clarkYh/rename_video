import os
import sys
import re
import json
import argparse
import requests
import subprocess
from pathlib import Path
from datetime import datetime
"""
使用指南:

基本用法：
python re_name.py movie "F:\\Movies\\电影\\天才少女 2017" --dry-run

参数说明:
- 第一个参数: 媒体类型 (movie, tv, documentary, anime, special)
- 第二个参数: 文件或目录路径
- --dry-run: 测试模式，不执行实际重命名
- --style: 命名风格选择（见下方风格选择示例）
- -v/--verbose: 显示详细信息
- -r/--recursive: 递归处理子目录

路径处理示例:
- 双引号包裹路径（推荐）：
  python re_name.py movie "F:\\Movies\\电影\\天才少女 2017" --dry-run
- PowerShell中转义空格：
  python re_name.py movie F:\\Movies\\电影\\天才少女` 2017 --dry-run
- 使用相对路径：
  python re_name.py movie "天才少女 2017" --dry-run

风格选择示例:
- 标准格式 (standard): 
  python re_name.py movie "天才少女 2017" --style standard
  结果: 天才少女 (2017) [1080P H264 AAC 2.0]
- 点分隔格式 (dot): 
  python re_name.py movie "天才少女 2017" --style dot
  结果: 天才少女.2017.1080P.H264.AAC.2.0.mp4
- VidHub格式 (vidhub):
  python re_name.py movie "天才少女 2017" --style vidhub
  结果: 天才少女.2017.1080P.H264.AAC.2.0.mp4
- Plex/Emby格式 (plex):
  python re_name.py movie "天才少女 2017" --style plex
  结果: 天才少女 (2017).mp4
- Jellyfin格式 (jellyfin):
  python re_name.py movie "天才少女 2017" --style jellyfin
  结果: 天才少女 (2017).mp4
- Kodi格式 (kodi):
  python re_name.py movie "天才少女 2017" --style kodi
  结果: 天才少女 (2017) {tmdb-1234567}.mp4
- 简化中文格式 (cn-simple):
  python re_name.py movie "天才少女 2017" --style cn-simple
  结果: 天才少女（2017）.mp4
- OSMC格式 (osmc):
  python re_name.py movie "天才少女 2017" --style osmc
  结果: 天才少女_2017_1080P_H264_AAC_2.0.mp4
  结果: 天才少女.2017.1080P.H264.AAC.2.0
- VidHub格式: 
  python re_name.py tv "星际牛仔" --style vidhub
  结果: 星际牛仔.1998.S01E01.1080P.H264.AAC.2.0
- Plex/Emby格式:
  python re_name.py movie "天才少女 2017" --style plex
  结果: 天才少女 (2017)
  python re_name.py tv "星际牛仔" --style plex
  结果: 星际牛仔 (1998)/星际牛仔 - S01E01 - 集标题
- Jellyfin格式:
  python re_name.py tv "星际牛仔" --style jellyfin
  结果: 星际牛仔 (1998)/Season 01/星际牛仔 - S01E01
- Kodi格式:
  python re_name.py movie "天才少女 2017" --style kodi
  结果: 天才少女 (2017) {tmdb-400928}
- 简化中文格式:
  python re_name.py movie "天才少女 2017" --style cn-simple
  结果: 天才少女（2017）
- OSMC格式:
  python re_name.py movie "天才少女 2017" --style osmc
  结果: 天才少女_2017_1080P_H264
"""
# TMDB API配置
TMDB_API_KEY = 'API'  # 替换为你的TMDB API密钥
TMDB_BASE_URL = 'https://api.themoviedb.org/3'
TMDB_IMAGE_URL = 'https://image.tmdb.org/t/p/original'

# 支持的视频文件扩展名
VIDEO_EXTENSIONS = ['.mp4', '.mkv', '.avi', '.mov', '.wmv', '.m4v', '.flv', '.ts', '.webm']

# 支持的媒体类型
MEDIA_TYPES = {
    'movie': '电影',
    'tv': '剧集',
    'documentary': '纪录片',
    'anime': '动画',
    'special': '特别节目'
}

class TMDBClient:
    """TMDB API客户端类"""
    
    def __init__(self, api_key, language='zh-CN'):
        self.api_key = api_key
        self.language = language
        self.headers = {
            'Authorization': f'Bearer {self.api_key}',
            'Content-Type': 'application/json;charset=utf-8'
        }
        
    def search(self, query, media_type='movie', year=None):
        """搜索TMDB信息"""
        if media_type == 'tv':
            url = f'{TMDB_BASE_URL}/search/tv'
        else:
            url = f'{TMDB_BASE_URL}/search/movie'
            
        params = {
            'query': query,
            'language': self.language
        }
        
        if year:
            params['year'] = year
            
        try:
            response = requests.get(url, params=params, headers=self.headers)
            response.raise_for_status()
            result = response.json()
            
            if 'total_results' in result and result['total_results'] == 0:
                print(f"DEBUG: API查询失败: URL={url}, 参数={params}")
            elif 'total_results' in result:
                print(f"DEBUG: API找到结果: {result['total_results']} 个匹配")
            
            return result
        except Exception as e:
            print(f"DEBUG: API请求出错: {str(e)}")
            return {'results': []}
    
    def get_details(self, item_id, media_type='movie'):
        """获取详细信息"""
        if media_type == 'tv':
            url = f'{TMDB_BASE_URL}/tv/{item_id}'
        else:
            url = f'{TMDB_BASE_URL}/movie/{item_id}'
            
        params = {
            'language': self.language,
            'append_to_response': 'credits,release_dates'
        }
        
        try:
            response = requests.get(url, params=params, headers=self.headers)
            response.raise_for_status()
            return response.json()
        except Exception as e:
            print(f"DEBUG: 获取详情出错: {str(e)}")
            return {}
    
    def get_season_details(self, series_id, season_number):
        """获取剧集季信息"""
        url = f'{TMDB_BASE_URL}/tv/{series_id}/season/{season_number}'
        params = {
            'language': self.language
        }
        
        try:
            response = requests.get(url, params=params, headers=self.headers)
            response.raise_for_status()
            return response.json()
        except Exception as e:
            print(f"DEBUG: 获取季度详情出错: {str(e)}")
            return {}
    
    def download_poster(self, poster_path, output_path):
        """下载海报"""
        if not poster_path:
            return False
            
        url = f'{TMDB_IMAGE_URL}{poster_path}'
        try:
            response = requests.get(url, headers=self.headers)
            response.raise_for_status()
            
            with open(output_path, 'wb') as f:
                f.write(response.content)
            return True
        except Exception as e:
            print(f"DEBUG: 下载海报出错: {str(e)}")
            return False

class VideoAnalyzer:
    """视频文件分析类"""
    
    @staticmethod
    def get_video_metadata(filepath):
        """获取视频元数据"""
        if not os.path.exists(filepath):
            return None
            
        cmd = ['ffprobe', '-v', 'quiet', '-print_format', 'json', 
               '-show_format', '-show_streams', filepath]
        
        try:
            result = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
            metadata = json.loads(result.stdout)
            return metadata
        except Exception as e:
            print(f"错误: 无法获取视频元数据 - {str(e)}")
            return None
    
    @staticmethod
    def parse_metadata(metadata):
        """解析视频元数据"""
        if not metadata:
            return {}
            
        result = {
            'format': '',
            'resolution': '',
            'codec': '',
            'audio': '',
            'duration': 0,
            'bitrate': 0,
            'fps': 0,
            'hdr': False
        }
        
        # 处理格式信息
        if 'format' in metadata:
            fmt = metadata['format']
            result['format'] = fmt.get('format_name', '').split(',')[0].upper()
            result['duration'] = float(fmt.get('duration', 0))
            result['bitrate'] = int(int(fmt.get('bit_rate', 0)) / 1000)
        
        # 处理流信息
        if 'streams' in metadata:
            for stream in metadata['streams']:
                # 视频流
                if stream.get('codec_type') == 'video' and not result['resolution']:
                    result['codec'] = stream.get('codec_name', '').upper()
                    result['resolution'] = f"{stream.get('width', 0)}x{stream.get('height', 0)}"
                    
                    # 检查是否4K/2K
                    height = int(stream.get('height', 0))
                    if height >= 2160:
                        result['resolution'] = '4K'
                    elif height >= 1440:
                        result['resolution'] = '2K'
                    elif height >= 1080:
                        result['resolution'] = '1080P'
                    elif height >= 720:
                        result['resolution'] = '720P'
                    
                    # 帧率
                    fps_str = stream.get('r_frame_rate', '0/0')
                    if '/' in fps_str:
                        num, den = map(int, fps_str.split('/'))
                        if den != 0:
                            result['fps'] = round(num / den)
                    
                    # HDR检查
                    if any(key in stream for key in ['color_transfer', 'color_space']):
                        color_transfer = stream.get('color_transfer', '').lower()
                        color_space = stream.get('color_space', '').lower()
                        if 'smpte2084' in color_transfer or 'bt2020' in color_space:
                            result['hdr'] = True
                
                # 音频流
                if stream.get('codec_type') == 'audio' and not result['audio']:
                    audio_codec = stream.get('codec_name', '').upper()
                    audio_channels = stream.get('channels', 0)
                    
                    if audio_codec in ['DTS', 'DTS-HD']:
                        result['audio'] = f"DTS-HD {audio_channels}.1"
                    elif audio_codec == 'AC3':
                        result['audio'] = f"Dolby {audio_channels}.1"
                    elif audio_codec == 'EAC3':
                        result['audio'] = f"Dolby Digital+ {audio_channels}.1"
                    elif audio_codec == 'TRUEHD':
                        result['audio'] = f"Dolby TrueHD {audio_channels}.1"
                    else:
                        result['audio'] = f"{audio_codec} {audio_channels}.0"
        
        return result

class MediaRenamer:
    """媒体文件重命名类"""
    
    def __init__(self, tmdb_client, dry_run=False, verbose=False, naming_style='standard'):
        self.tmdb_client = tmdb_client
        self.dry_run = dry_run
        self.verbose = verbose
        self.naming_style = naming_style
    
    def parse_filename(self, filename):
        """尝试从文件名解析信息"""
        info = {}
        
        # 尝试提取年份 - 支持多种格式：(2021)、[2021]、2021、"2021年"等
        year_match = re.search(r'[\(\[\s]?(19\d{2}|20\d{2})[\)\]\s年]?', filename)
        if year_match:
            info['year'] = year_match.group(1)
        
        # 尝试提取季和集信息 - 支持多种格式
        # 1. 标准格式: S01E01, s01e01, S1E1, 等
        season_ep_match = re.search(r'[Ss](\d{1,2})[Ee](\d{1,2})', filename)
        if season_ep_match:
            info['season'] = int(season_ep_match.group(1))
            info['episode'] = int(season_ep_match.group(2))
        
        # 2. 点分隔格式: S01.E01, s01.e01
        if 'season' not in info:
            season_ep_match = re.search(r'[Ss](\d{1,2})\.?[Ee](\d{1,2})', filename)
            if season_ep_match:
                info['season'] = int(season_ep_match.group(1))
                info['episode'] = int(season_ep_match.group(2))
        
        # 3. 中文格式: 第X季第Y集, 第X季 第Y集
        if 'season' not in info:
            season_ep_match = re.search(r'第\s*(\d{1,2})\s*季.*?第\s*(\d{1,2})\s*[集话]', filename)
            if season_ep_match:
                info['season'] = int(season_ep_match.group(1))
                info['episode'] = int(season_ep_match.group(2))
        
        # 4. 特殊格式: 第x季, 季x集x
        if 'season' not in info:
            # 只有季信息
            season_match = re.search(r'第\s*(\d{1,2})\s*季', filename)
            if season_match:
                info['season'] = int(season_match.group(1))
            
            # 只有集信息
            episode_match = re.search(r'第\s*(\d{1,2})\s*[集话]', filename)
            if episode_match and 'episode' not in info:
                info['episode'] = int(episode_match.group(1))
                
        # 5. 常见剧集格式如 EP01, E01, 等
        if 'episode' not in info:
            episode_match = re.search(r'(?:^|[^a-zA-Z])(?:EP|E)(\d{1,3})(?:$|[^a-zA-Z0-9])', filename, re.IGNORECASE)
            if episode_match:
                info['episode'] = int(episode_match.group(1))
                
        return info
    
    def get_clean_name(self, filename):
        """获取用于搜索的干净名称"""
        # 移除扩展名
        name = os.path.splitext(filename)[0]
        
        # 先处理常见分隔符，将点号和下划线替换为空格，以便更好地处理不同命名风格
        temp_name = name
        # 处理季集标记，预先替换为特殊标记以保护它们
        temp_name = re.sub(r'[Ss]\d{1,2}\.[Ee]\d{1,2}', lambda m: m.group().replace('.', '_SEPDOT_'), temp_name)
        # 将普通点号替换为空格
        temp_name = re.sub(r'\.', ' ', temp_name)
        # 将保护的季集标记中的特殊标记恢复为点号
        temp_name = temp_name.replace('_SEPDOT_', '.')
        # 处理其他分隔符
        temp_name = re.sub(r'_', ' ', temp_name)  # 将下划线替换为空格
        # 将独立的连字符替换为空格，保留前后有空格的连字符
        temp_name = re.sub(r'(\S)-(\S)', r'\1 \2', temp_name)
        
        # 移除常见标识
        patterns = [
            # 分辨率标记
            r'\b\d{3,4}[pP]\b|\b(720|1080|2160|4[kK]|8[kK]|UHD)\b',  
            
            # HDR/SDR和色彩相关标记
            r'\b(HDR|DV|DoVi|Dolby[ -]?Vision|SDR|10bit|HEVC|10[ -]?bit)\b',  
            
            # 网站和组织标记
            r'\b[Xx][Xx][Xx]\b|\bBT\d{4}\b|\b(YTS|YIFY|RARBG|ETRG|FGT)\b',
            
            # 年份（独立存在的年份数字，不作为季集标记的一部分）
            r'\b(19\d{2}|20\d{2})\b(?!\s*[Ss]\d{1,2})',  
            
            # 季集标记（多种格式）
            r'\b[Ss](\d{1,2})[Ee](\d{1,2})\b|\b[Ss](\d{1,2})\.?[Ee](\d{1,2})\b|\b第\s*\d+\s*[季集]\b',  
            
            # 各种括号内容
            r'\[[^\]]*\]|\([^\)]*\)|【[^】]*】|《[^》]*》',  
            
            # 视频来源标记
            r'\b(BluRay|Blu-ray|WEB[ -]?DL|WEBDL|WEBRip|REMUX|DVDRip|HDRip|HDTV|AMZN|NETFLIX|NF|HULU|DSNP)\b',  
            
            # 编码标记
            r'\b(x264|x265|H264|H265|HEVC|AVC|H\.264|H\.265|MPEG|AV1|VP9)\b',  
            
            # 音频标记
            r'\b(DTS|DD|AC3|AAC|DTS[ -]?HD|TrueHD|Atmos|DDP|EAC3|FLAC|MP3)\b|\b\d\.\d(?:ch)?\b',
            
            # 带宽和比特率标记
            r'\b\d+[ ]?kbps\b|\b\d+[ ]?[Mm][Bb]ps\b',
            
            # 语言和字幕标记
            r'\b(国语|粤语|英语|日语|韩语|双语|三语|中字|英字|中英|简繁|内嵌|外挂|官方|译制)\b',
        ]
        
        # 应用清理模式
        for pattern in patterns:
            temp_name = re.sub(pattern, ' ', temp_name)
        
        # 移除多余的空格和特殊符号
        temp_name = re.sub(r'[\.\-_\(\)\[\]《》【】\/\\、]', ' ', temp_name)
        temp_name = re.sub(r'\s+', ' ', temp_name).strip()
        
        # 如果清理后名称为空或太短，返回原始名称的第一部分（可能是电影的真实名称）
        if not temp_name or len(temp_name) < 2:
            # 尝试提取文件名中的第一个有意义的单词组
            parts = re.split(r'[ \.\-_\(\)\[\]《》【】]', name)
            filtered_parts = [p for p in parts if p and len(p) > 1 and not p.isdigit()]
            if filtered_parts:
                return filtered_parts[0]
            return name.split()[0] if name.split() else name
            
        return temp_name
        
    def search_media(self, name, media_type, year=None):
        """搜索媒体信息"""
        clean_name = self.get_clean_name(name)
        if not clean_name:
            return None
            
        if self.verbose:
            print(f"搜索TMDB: 类型={media_type}, 名称='{clean_name}', 年份={year}")
        
        # 尝试精确搜索（包含年份）
        results = None
        if year:
            results = self.tmdb_client.search(clean_name, media_type, year)
            
        # 如果精确搜索失败，尝试不带年份搜索
        if not results or not results.get('results'):
            results = self.tmdb_client.search(clean_name, media_type)
            
        # 如果清理名称搜索失败，尝试使用原始名称
        if not results.get('results'):
            if self.verbose:
                print(f"清理后名称未找到匹配，尝试原始名称: {name}")
            results = self.tmdb_client.search(name, media_type, year)
            
        # 尝试映射常见中文电影名到英文名进行搜索
        if not results.get('results'):
            english_mapping = {
                "天才少女": "Gifted",
                "了不起的菲丽西": "Leap!",
                "海洋奇缘": "Moana",
                "寻梦环游记": "Coco",
                # 可以添加更多常见映射...
            }
            
            # 尝试从文件名中提取关键词进行映射
            for cn_title, en_title in english_mapping.items():
                if cn_title in name or cn_title in clean_name:
                    if self.verbose:
                        print(f"尝试使用英文名称搜索: {cn_title} -> {en_title}")
                    results = self.tmdb_client.search(en_title, media_type, year)
                    if results.get('results'):
                        break
            
        if not results.get('results'):
            if self.verbose:
                print(f"无法在TMDB找到: {name}")
            return None
            
        # 获取第一个结果
        item = results['results'][0]
        item_id = item['id']
        
        # 获取详细信息
        details = self.tmdb_client.get_details(item_id, media_type)
        
        return details
    
    def generate_filename(self, media_info, file_meta, media_type, season=None, episode=None, naming_style='standard'):
        """
        生成新文件名
        
        参数:
            naming_style: 命名风格
                - 'standard': 标准格式 "片名 (年份) [视频信息]"
                - 'dot': 点分隔格式 "片名.年份.视频信息"
                - 'vidhub': VidHub格式 "片名.年份.S01E01.视频信息"
        """
        # 基本信息
        if media_type == 'tv':
            title = media_info.get('name', '')
            year = media_info.get('first_air_date', '')[:4] if media_info.get('first_air_date') else ''
        else:
            title = media_info.get('title', '')
            year = media_info.get('release_date', '')[:4] if media_info.get('release_date') else ''
        
        # 替换文件名中的非法字符
        title = re.sub(r'[\\/*?:"<>|]', '', title)
        
        # 获取并格式化视频元数据
        meta_parts = []
        
        # 分辨率
        if file_meta.get('resolution'):
            meta_parts.append(file_meta['resolution'])
        
        # HDR标记
        if file_meta.get('hdr'):
            meta_parts.append('HDR')
        
        # 视频编码
        if file_meta.get('codec'):
            meta_parts.append(file_meta['codec'])
        
        # 音频信息
        if file_meta.get('audio'):
            meta_parts.append(file_meta['audio'])
        
        # 根据命名风格生成文件名
        if naming_style == 'dot':
            # 点分隔风格: 片名.年份.视频信息
            if media_type == 'tv' and season is not None and episode is not None:
                filename = f"{title}.{year}.S{season:02d}E{episode:02d}"
                
                # 尝试获取集标题
                episode_title = self._get_episode_title(media_info, season, episode)
                if episode_title:
                    filename += f".{episode_title}"
                
                if meta_parts:
                    filename += f".{'.'.join(meta_parts)}"
            else:
                # 电影
                filename = f"{title}.{year}"
                if meta_parts:
                    filename += f".{'.'.join(meta_parts)}"
                    
        elif naming_style == 'vidhub':
            # VidHub风格: 片名.年份.视频信息
            if media_type == 'tv' and season is not None and episode is not None:
                filename = f"{title}.{year}.S{season:02d}E{episode:02d}"
                if meta_parts:
                    filename += f".{'.'.join(meta_parts)}"
            else:
                # 电影
                filename = f"{title}.{year}"
                if meta_parts:
                    filename += f".{'.'.join(meta_parts)}"
                    
        elif naming_style == 'plex':
            # Plex/Emby风格
            if media_type == 'tv' and season is not None and episode is not None:
                # 在Plex中，TV剧集通常在一个文件夹中，格式为 "剧名 (年份)/剧名 - S01E01 - 集标题"
                # 但这里我们只处理文件名，所以只生成剧集部分
                episode_title = self._get_episode_title(media_info, season, episode)
                if episode_title:
                    filename = f"{title} - S{season:02d}E{episode:02d} - {episode_title}"
                else:
                    filename = f"{title} - S{season:02d}E{episode:02d}"
            else:
                # 电影在Plex中通常直接是"片名 (年份)"
                filename = f"{title} ({year})"
                
        elif naming_style == 'jellyfin':
            # Jellyfin风格
            if media_type == 'tv' and season is not None and episode is not None:
                # 在Jellyfin中，TV剧集通常格式为 "剧名 (年份)/Season XX/剧名 - S01E01"
                # 这里我们只处理文件部分
                filename = f"{title} - S{season:02d}E{episode:02d}"
            else:
                # 电影在Jellyfin中通常也是"片名 (年份)"
                filename = f"{title} ({year})"
                
        elif naming_style == 'kodi':
            # Kodi风格，带TMDB ID
            if media_type == 'tv' and season is not None and episode is not None:
                # Kodi TV剧集通常使用S01E01格式
                episode_title = self._get_episode_title(media_info, season, episode)
                if episode_title:
                    filename = f"{title} - S{season:02d}E{episode:02d} - {episode_title}"
                else:
                    filename = f"{title} - S{season:02d}E{episode:02d}"
            else:
                # Kodi电影支持在文件名中添加tmdb-ID
                tmdb_id = media_info.get('id', '')
                if tmdb_id:
                    filename = f"{title} ({year}) {{tmdb-{tmdb_id}}}"
                else:
                    filename = f"{title} ({year})"
                
        elif naming_style == 'cn-simple':
            # 简化中文风格：片名（年份）
            if media_type == 'tv' and season is not None and episode is not None:
                filename = f"{title}（{year}）第{season}季第{episode}集"
                # 可选：添加集标题
                episode_title = self._get_episode_title(media_info, season, episode)
                if episode_title:
                    filename += f"：{episode_title}"
            else:
                # 电影格式：片名（年份）
                filename = f"{title}（{year}）"
                
        elif naming_style == 'osmc':
            # OSMC风格：片名_年份_视频信息
            if media_type == 'tv' and season is not None and episode is not None:
                filename = f"{title}_S{season:02d}E{episode:02d}_{year}"
                if meta_parts:
                    filename += f"_{'_'.join(meta_parts)}"
            else:
                # 电影格式
                filename = f"{title}_{year}"
                if meta_parts:
                    filename += f"_{'_'.join(meta_parts)}"
                
        else:
            # 标准风格 (默认): 片名 (年份) [视频信息]
            if media_type == 'tv' and season is not None and episode is not None:
                # 剧集格式: 剧名 (年份) - S01E01 - 集标题 [视频信息]
                filename = f"{title} ({year}) - S{season:02d}E{episode:02d}"
                
                # 尝试获取集标题
                episode_title = self._get_episode_title(media_info, season, episode)
                if episode_title:
                    filename += f" - {episode_title}"
                    
                if meta_parts:
                    filename += f" [{' '.join(meta_parts)}]"
            else:
                # 电影格式: 片名 (年份) [视频信息]
                filename = f"{title} ({year})"
                if meta_parts:
                    filename += f" [{' '.join(meta_parts)}]"
                
        return filename
    
    def _get_episode_title(self, media_info, season, episode):
        """获取剧集标题，根据不同命名风格可能需要不同的处理方式"""
        episode_title = ''
        if 'seasons' in media_info:
            for s in media_info.get('seasons', []):
                if s.get('season_number') == season:
                    season_details = self.tmdb_client.get_season_details(media_info['id'], season)
                    for ep in season_details.get('episodes', []):
                        if ep.get('episode_number') == episode:
                            episode_title = ep.get('name', '')
                            break
        
        # 对剧集标题进行风格相关的处理
        if episode_title:
            # 清理标题中不适合文件名的字符
            episode_title = self.sanitize_filename(episode_title)
            
            # 根据命名风格进行特定处理
            if self.naming_style == 'dot':
                episode_title = episode_title.replace(' ', '.')
            elif self.naming_style == 'cn-simple':
                # 对于简体中文风格，可以保持空格，但确保使用中文标点
                episode_title = episode_title.replace(':', '：').replace('?', '？').replace('!', '！')
            elif self.naming_style == 'osmc':
                # OSMC风格使用下划线替换空格
                episode_title = episode_title.replace(' ', '_')
                
        return episode_title
    
    def rename_file(self, filepath, media_type):
        """重命名单个文件"""
        directory = os.path.dirname(filepath)
        filename = os.path.basename(filepath)
        folder_name = os.path.basename(directory)
        ext = os.path.splitext(filename)[1]
        
        if ext.lower() not in VIDEO_EXTENSIONS:
            return False
            
        # 解析文件名和文件夹名信息
        file_parsed_info = self.parse_filename(filename)
        folder_parsed_info = self.parse_filename(folder_name)
        
        # 提取视频元数据
        file_meta = VideoAnalyzer.parse_metadata(VideoAnalyzer.get_video_metadata(filepath))
        
        # 首先尝试从文件名搜索
        media_info = self.search_media(filename, media_type, file_parsed_info.get('year'))
        
        # 如果文件名搜索失败，尝试从文件夹名搜索
        if not media_info:
            if self.verbose:
                print(f"文件名未找到匹配，尝试使用文件夹名: {folder_name}")
            media_info = self.search_media(folder_name, media_type, folder_parsed_info.get('year'))
            
        # 如果仍然失败，则返回失败
        if not media_info:
            if self.verbose:
                print(f"文件名和文件夹名均未找到匹配: {filename}")
            return False
            
        # 生成新文件名
        naming_style = getattr(self, 'naming_style', 'standard')  # 默认使用标准风格
        new_filename = self.generate_filename(
            media_info, 
            file_meta, 
            media_type, 
            file_parsed_info.get('season'), 
            file_parsed_info.get('episode'),
            naming_style=naming_style
        ) + ext
        
        # 文件名相同，不需要重命名
        if filename == new_filename:
            print(f"文件名已符合标准: {filename}")
            return False
            
        new_filepath = os.path.join(directory, new_filename)
        
        print(f"重命名: {filename} -> {new_filename}")
        
        if not self.dry_run:
            # 防止同名文件冲突
            if os.path.exists(new_filepath):
                new_filepath = os.path.join(directory, f"{os.path.splitext(new_filename)[0]} ({datetime.now().strftime('%H%M%S')}){ext}")
                print(f"文件已存在，重命名为: {os.path.basename(new_filepath)}")
            
            try:
                os.rename(filepath, new_filepath)
                
                # 下载海报
                poster_path = media_info.get('poster_path')
                if poster_path:
                    poster_file = os.path.join(directory, f"{os.path.splitext(new_filename)[0]}.jpg")
                    if self.tmdb_client.download_poster(poster_path, poster_file):
                        print(f"下载海报: {os.path.basename(poster_file)}")
                
                return True
            except Exception as e:
                print(f"重命名失败: {str(e)}")
                return False
        
        return True
    
    def search_folder_media(self, folder_path, media_type):
        """从文件夹名称搜索媒体信息"""
        folder_name = os.path.basename(folder_path)
        parsed_info = self.parse_filename(folder_name)
        
        return self.search_media(folder_name, media_type, parsed_info.get('year'))
    
    def process_directory(self, directory, media_type, recursive=False):
        """处理整个目录"""
        success_count = 0
        failed_count = 0
        
        # 处理单个文件
        if os.path.isfile(directory):
            if self.rename_file(directory, media_type):
                return 1, 0
            else:
                return 0, 1
                
        # 处理目录
        # 先尝试获取当前文件夹的媒体信息，以便后续处理时复用
        folder_media_info = None
        has_video_files = False
        
        # 检查目录中是否有视频文件
        print(f"DEBUG: 检查目录: {directory}")
        try:
            dir_items = os.listdir(directory)
            print(f"DEBUG: 目录中的文件数量: {len(dir_items)}")
            for item in dir_items:
                item_path = os.path.join(directory, item)
                if os.path.isfile(item_path):
                    ext = os.path.splitext(item)[1].lower()
                    print(f"DEBUG: 文件: {item}, 扩展名: {ext}, 是视频?: {ext in VIDEO_EXTENSIONS}")
                    if ext in VIDEO_EXTENSIONS:
                        has_video_files = True
                        break
        except Exception as e:
            print(f"DEBUG: 读取目录出错: {str(e)}")
                
        # 如果有视频文件，尝试获取文件夹媒体信息
        if has_video_files:
            folder_media_info = self.search_folder_media(directory, media_type)
            if folder_media_info and self.verbose:
                print(f"从文件夹名称获取到媒体信息: {folder_media_info.get('title') or folder_media_info.get('name')}")
        
        for item in os.listdir(directory):
            item_path = os.path.join(directory, item)
            
            # 跳过脚本自身
            if os.path.isfile(item_path) and item == os.path.basename(__file__):
                continue
                
            if os.path.isfile(item_path):
                if os.path.splitext(item)[1].lower() in VIDEO_EXTENSIONS:
                    if self.rename_file(item_path, media_type):
                        success_count += 1
                    else:
                        failed_count += 1
            elif recursive and os.path.isdir(item_path):
                s, f = self.process_directory(item_path, media_type, recursive)
                success_count += s
                failed_count += f
                
        return success_count, failed_count

def main():
    parser = argparse.ArgumentParser(description='TMDB媒体文件自动重命名工具')
    parser.add_argument('media_type', choices=MEDIA_TYPES.keys(), help='媒体类型')
    parser.add_argument('path', type=str, help='文件或目录路径')
    parser.add_argument('-r', '--recursive', action='store_true', help='递归处理子目录')
    parser.add_argument('--dry-run', action='store_true', help='测试模式，不执行实际重命名')
    parser.add_argument('-v', '--verbose', action='store_true', help='显示详细信息')
    parser.add_argument('--style', choices=['standard', 'dot', 'vidhub', 'plex', 'jellyfin', 'kodi', 'cn-simple', 'osmc'], 
                      default='standard', 
                      help='命名风格:\n'
                           '  standard: 标准格式 "片名 (年份) [视频信息]"\n'
                           '  dot: 点分隔格式 "片名.年份.视频信息"\n'
                           '  vidhub: VidHub格式 "片名.年份.S01E01.视频信息"\n'
                           '  plex: Plex/Emby格式 "片名 (年份)/片名 - S01E01 - 集标题"\n'
                           '  jellyfin: Jellyfin格式 "片名 (年份)/Season 01/片名 - S01E01"\n'
                           '  kodi: Kodi格式 "片名 (年份) {tmdb-ID}"\n'
                           '  cn-simple: 简化中文格式 "片名（年份）"\n'
                           '  osmc: OSMC格式 "片名_年份_视频信息"')
    
    # 处理命令行参数
    try:
        args = parser.parse_args()
    except Exception as e:
        print(f"参数解析错误: {str(e)}")
        print("用法示例: python re_name.py movie \"F:\\Movies\\电影\\天才少女 2017\" --dry-run")
        return
    
    # 检查TMDB API KEY
    if TMDB_API_KEY == '你的TMDB_API_KEY':
        print("错误: 请在脚本中设置你的TMDB API KEY")
        return
    
    # 初始化TMDB客户端
    tmdb_client = TMDBClient(TMDB_API_KEY)
    
    # 初始化重命名器
    renamer = MediaRenamer(tmdb_client, args.dry_run, args.verbose, args.style)
    
    # 处理路径中可能的转义字符和引号问题
    path = args.path
    # 移除可能的引号
    if (path.startswith('"') and path.endswith('"')) or (path.startswith("'") and path.endswith("'")):
        path = path[1:-1]
    
    # 处理Windows路径中的反斜杠
    path = os.path.normpath(path)
    
    # 尝试解决相对路径问题
    if not os.path.isabs(path):
        path = os.path.abspath(path)
    
    # 验证路径
    print(f"DEBUG: 处理的路径 = {path}")
    print(f"DEBUG: 路径存在检查 = {os.path.exists(path)}")
    print(f"DEBUG: 是否为目录 = {os.path.isdir(path)}")
    print(f"DEBUG: 是否为文件 = {os.path.isfile(path)}")
    
    if not os.path.exists(path):
        print(f"错误: 路径不存在 - {path}")
        print(f"当前工作目录: {os.getcwd()}")
        print("提示: 对于包含空格的路径，请使用双引号包裹")
        return
    
    print(f"开始处理 {MEDIA_TYPES[args.media_type]} - {'测试模式' if args.dry_run else '执行模式'}")
    print(f"路径: {path} {'(递归)' if args.recursive else ''}")
    
    # 处理路径
    success, failed = renamer.process_directory(path, args.media_type, args.recursive)
    
    # 显示统计
    print(f"\n处理完成! 成功: {success}, 失败: {failed}")

if __name__ == "__main__":
    main()
